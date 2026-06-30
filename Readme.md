# High-Throughput HTML Downloader

## Step 1: Scope And Constraints

The downloader is optimized to download as many unique HTML pages as possible within a user-configured time window.

Throughput is the primary goal. The application should demonstrate technical decisions that increase the number of completed HTML page downloads during the configured run time.

## Functional Requirements

- Download HTML pages from 4 configured website domains.
- Run for a user-configured duration.
- Start no new downloads after the time window expires.
- Finish already-started downloads gracefully.
- Download each unique web page only once.
- Download only text from HTML pages.
- Ignore images, videos, CSS, JavaScript bundles, fonts, archives, and other non-HTML assets.
- Report the following for every downloaded page:
  - URL
  - page size in KB
  - local download location
  - download speed
- Report average download speed across all completed page downloads.

## Explicit Non-Goals

The following are intentionally out of scope unless separately requested:

- polished UI
- containerization
- production-grade CLI design
- browser rendering
- JavaScript execution
- downloading page subresources
- image or video extraction
- broad automated test coverage
- HTML transformation or content cleanup

## Success Criteria

The implementation should be evaluated primarily on:

- number of unique HTML pages downloaded during the configured time window
- efficient use of network I/O
- correct deduplication of URLs
- correct no-new-downloads-after-expiry behavior
- graceful completion of in-flight downloads
- accurate per-page size, location, and speed reporting
- accurate average speed reporting

This project should favor implementation choices that improve download throughput over application form, packaging, or presentation polish.

## Step 2: Async I/O Concurrency Model

Use an asynchronous, event-driven downloader instead of a thread-per-request or process-per-request model.

The download workload is I/O-bound. Most elapsed time is spent waiting on DNS, TCP/TLS handshakes, remote server response time, and network reads. A 4-core server should therefore keep many HTTP requests in flight concurrently instead of limiting itself to 4 active downloads.

Chosen implementation stack:

- Python `asyncio`
- `aiohttp`
- one persistent HTTP client session
- connection pooling and keep-alive
- async workers coordinated through shared queues and semaphores in later steps

This model lets the application use a small number of OS threads while still maintaining hundreds of concurrent downloads. CPU cores remain available for lightweight HTML parsing, URL normalization, hashing, metrics, and file writes.

Do not use 4 worker threads simply because the server has 4 CPU cores. That would leave the downloader idle whenever those workers are blocked on network I/O.

Code added in this step:

- `requirements.txt` pins `aiohttp`.
- `downloader/config.py` defines throughput-oriented defaults for concurrency, DNS caching, and timeouts.
- `downloader/http_client.py` creates a reusable async HTTP session with connection pooling, keep-alive, DNS cache, and request timeouts.

## Step 3: Queue-Based URL Frontier

Use a bounded async queue as the URL frontier.

The frontier is the pipeline of URLs waiting to be downloaded. Seed URLs from the 4 configured domains enter the queue first. Later, downloaded HTML pages will be parsed for links, and newly discovered page URLs will be added back to the same queue.

This decision keeps workers busy without tying URL discovery to a fixed batch. As soon as a worker finishes a page, it can take another URL from the frontier while other workers continue downloading.

The queue is bounded to avoid unbounded memory growth during large crawls. The initial default is:

```text
queue_max_size = 100000
```

Code added in this step:

- `downloader/frontier.py` defines `UrlFrontier`, a bounded `asyncio.Queue` wrapper.
- `DownloaderConfig.queue_max_size` controls frontier capacity.
- `UrlFrontier.seed()` loads initial domain seed URLs.
- `UrlFrontier.enqueue()` and `UrlFrontier.dequeue()` provide async worker-facing queue operations.

URL normalization is intentionally handled in a later step so each technical decision remains isolated.

## Step 4: URL Deduplication

Deduplicate URLs before adding them to the frontier.

Every unique web page should be downloaded only once. The downloader therefore tracks a shared `seen_urls` set inside the URL frontier. A URL is marked as seen before it is queued, not after it is downloaded.

This matters for throughput. If multiple pages link to the same target, duplicate queue entries waste worker capacity and reduce the number of unique pages downloaded in the time window.

The check-and-add operation is kept together:

```python
if url in seen_urls:
    return False
seen_urls.add(url)
await queue.put(url)
```

In a single-process async design, this is safe because there is no `await` between checking the set and adding to it. That prevents two async workers from accepting the same URL during link discovery.

Code added in this step:

- `UrlFrontier` now owns a `_seen_urls` set.
- `UrlFrontier.enqueue()` returns `True` when a URL is accepted and `False` when it was already seen.
- `UrlFrontier.seed()` returns the number of accepted seed URLs.
- `UrlFrontier.seen_count` exposes the total number of unique URLs accepted by the frontier.

## Step 5: URL Normalization

Normalize URLs before deduplication.

The same web page can appear as several different URL strings. Without normalization, the frontier may treat equivalent URLs as separate pages and waste downloads on duplicates.

Normalization rules:

- Resolve relative URLs against the source page URL.
- Reject non-HTTP and non-HTTPS schemes.
- Remove URL fragments.
- Lowercase scheme and hostname.
- Remove default ports such as `:80` for HTTP and `:443` for HTTPS.
- Ensure an empty path becomes `/`.
- Remove common tracking query parameters such as `utm_*`, `fbclid`, and `gclid`.

This happens before the `seen_urls` check, so deduplication operates on normalized URL keys.

Code added in this step:

- `downloader/urls.py` defines `normalize_url()`.
- `UrlFrontier.enqueue()` accepts an optional `base_url` for relative link resolution.
- Invalid URLs are rejected before they enter the queue.
- The queue now stores normalized URLs only.

## Step 6: HTML-Only Filtering

Filter non-HTML resources before and after HTTP requests.

The downloader should spend the time window on HTML pages, not page assets. Images, videos, CSS, JavaScript, fonts, PDFs, archives, and data files consume bandwidth and worker capacity without increasing the completed HTML page count.

Filtering happens in two stages:

- Before request: reject URLs with obvious non-HTML file extensions.
- After response headers: accept only HTML content types.

Accepted response content types:

```text
text/html
application/xhtml+xml
```

Rejected pre-request extensions include images, videos, stylesheets, scripts, fonts, archives, PDFs, office files, and common feed/data files.

Code added in this step:

- `downloader/html_filter.py` defines `is_likely_html_url()` for pre-request URL filtering.
- `downloader/html_filter.py` defines `is_html_content_type()` for response header validation.
- `UrlFrontier.enqueue()` rejects obvious non-HTML asset URLs before they enter the queue.
- `downloader/__init__.py` exports the filtering helpers.

## Step 7: Global And Per-Domain Concurrency Controls

Use both a global concurrency limit and a per-domain concurrency limit.

The downloader should keep many requests active, but it should not let one domain consume all capacity. With 4 configured domains and equal page-size assumptions, the useful default is to divide total concurrency evenly across domains.

Initial defaults:

```text
global_concurrency = 300
per_domain_concurrency = 75
```

The global limit protects the local machine from too many simultaneous active downloads. The per-domain limit keeps scheduling fair across the 4 domains and avoids accidentally overloading one website while the others sit idle.

This is separate from the HTTP connector limits. Connector limits control open sockets; application-level semaphores control when workers are allowed to begin download work.

Code added in this step:

- `downloader/concurrency.py` defines `ConcurrencyLimiter`.
- `ConcurrencyLimiter.acquire(url)` is an async context manager that acquires the global semaphore and the URL domain's semaphore.
- Invalid URLs without hostnames are rejected with `ValueError`.
- `downloader/__init__.py` exports `ConcurrencyLimiter`.

## Step 8: Async Worker Lifecycle

Run many lightweight async workers that repeatedly pull URLs from the frontier and process them under concurrency limits.

Each worker follows this lifecycle:

1. Dequeue a normalized URL from the frontier.
2. Acquire the global concurrency semaphore.
3. Acquire the URL domain's semaphore.
4. Process the URL.
5. Count success or failure.
6. Mark the frontier task complete.
7. Repeat until the shared stop event is set.

The worker accepts a `process_url` coroutine instead of embedding download logic directly. This keeps scheduling separate from downloading, so later steps can add streaming, storage, link extraction, and metrics without changing the worker loop.

Failures are counted and isolated to the current URL. One failed page should not stop the downloader or cancel other active workers.

The worker count defaults to the global concurrency value:

```text
worker_count = global_concurrency
```

Code added in this step:

- `downloader/worker.py` defines `run_worker()`.
- `downloader/worker.py` defines `create_worker_tasks()` for launching a worker pool.
- `WorkerStats` tracks per-worker processed and failed URL counts.
- `DownloaderConfig.worker_count` defaults worker count to global concurrency.
- `downloader/__init__.py` exports the worker helpers.

## Step 9: Time-Window Shutdown Behavior

Stop starting new downloads when the configured time window expires, while allowing already-started downloads to finish.

The scheduler owns the run duration. It starts the worker pool, sleeps until the configured duration has elapsed, then sets a shared stop event. Workers check that event before dequeuing more work and again immediately before processing a URL.

This second check matters. A worker may dequeue a URL before expiry but then wait behind the global or per-domain semaphore. If the time window expires while it is waiting, that URL must not start downloading after the deadline.

Shutdown behavior:

- Before expiry: workers may dequeue and start downloads.
- At expiry: the scheduler sets the stop event.
- After expiry: workers do not start new downloads.
- Already-started downloads continue until their normal completion, failure, or request timeout.
- Worker tasks return stats after active work finishes.

The configured duration is therefore the cutoff for starting new work, not a hard process-kill deadline.

Code added in this step:

- `downloader/scheduler.py` defines `run_for_duration()`.
- `RunStats` aggregates processed, failed, and skipped-after-stop worker counts.
- `DownloaderConfig.duration_seconds` stores the user-configured run window.
- `WorkerStats.skipped_after_stop_count` tracks URLs dequeued but not processed because the run expired.
- `run_worker()` now re-checks the stop event before starting `process_url`.
- `downloader/__init__.py` exports the scheduler helpers.

## Step 10: Streaming Download To Disk

Stream accepted HTML responses directly to disk and measure page-level download metrics.

The downloader should not load entire pages into memory before writing them. Under high concurrency, buffering whole pages would increase memory pressure and reduce the number of active downloads the process can safely maintain.

Download flow:

1. Start timing immediately before the HTTP request.
2. Reject non-2xx responses.
3. Validate the response `Content-Type` is HTML.
4. Create the destination directory.
5. Stream response chunks to the destination file.
6. Count bytes as chunks are written.
7. Finish timing after the response stream completes.
8. Return URL, local path, size, elapsed time, and speed.

Default chunk size:

```text
download_chunk_size_bytes = 65536
```

Per-page metrics:

```text
size_kb = size_bytes / 1024
speed_kb_per_second = size_kb / elapsed_seconds
```

If streaming fails, the partial destination file is deleted so failed downloads are not reported as completed pages.

Code added in this step:

- `downloader/download.py` defines `download_html_page()`.
- `DownloadResult` reports URL, destination path, byte size, elapsed seconds, size KB, and speed KB/s.
- `DownloaderConfig.download_chunk_size_bytes` controls stream chunk size.
- `downloader/__init__.py` exports the download helpers.

Destination path generation is intentionally handled in the next step so this step stays focused on streaming and measurement.

## Step 11: Deterministic Hash-Based Storage Paths

Store downloaded pages using deterministic paths derived from the normalized URL.

URLs are not safe or convenient as filenames. They can be long, contain reserved filesystem characters, include query strings, and produce path collisions when different URLs share the same final segment.

Storage layout:

```text
downloads/
  example.com/
    3b15f98522c9f3a4f8c4d92f8f9d4a10.html
```

The domain directory keeps output inspectable by source website. The filename is a SHA-256 hash of the normalized URL, truncated to 32 hex characters by default. This gives stable paths across runs without leaking problematic URL characters into the filesystem.

The full normalized URL is used as the hash input so pages that differ by meaningful path or query string map to different files.

Code added in this step:

- `downloader/storage.py` defines `storage_path_for_url()`.
- `DownloaderConfig.output_dir` defaults to `downloads`.
- `downloader/__init__.py` exports `storage_path_for_url()`.

## Step 12: Reporting Metrics

Report per-page download metrics and final summary metrics from completed downloads.

Every successful HTML page download should report:

- URL
- page size in KB
- local download location
- download speed in KB/s

The final summary should report:

- number of completed page downloads
- total KB downloaded
- average page download speed
- aggregate throughput
- elapsed seconds

Average page speed is calculated from completed page speeds:

```text
average_speed = sum(page_speed_kb_per_second) / completed_page_count
```

Aggregate throughput is also useful for evaluating the whole run:

```text
aggregate_throughput = total_kb_downloaded / elapsed_seconds
```

If no pages are completed, average speed and aggregate throughput are reported as `0.00` instead of failing division.

Code added in this step:

- `downloader/reporting.py` defines `DownloadSummary`.
- `summarize_downloads()` calculates page count, total KB, average speed, and aggregate throughput.
- `format_download_result()` formats one page's required report fields.
- `format_download_summary()` formats final run metrics.
- `downloader/__init__.py` exports the reporting helpers.

## Step 13: Failure And Timeout Policy

Failures should be recorded and skipped without stopping the downloader.

Expected failures include:

- request timeout
- connection reset
- DNS or socket failure
- HTTP non-2xx response
- non-HTML response
- invalid or unreachable URL
- file write failure

The default retry policy is intentionally aggressive for throughput:

```text
max_retries = 0
```

Retrying every failed page can reduce the number of unique pages attempted within the configured time window. A retry can be enabled later for transient network failures, but the default should favor moving to new unique URLs quickly.

Timeout values are already part of the HTTP client configuration:

```text
connect_timeout_seconds = 3
read_timeout_seconds = 10
total_request_timeout_seconds = 15
```

Code added in this step:

- `downloader/failure.py` defines `RetryPolicy`.
- `downloader/failure.py` defines `DownloadFailure`.
- `DownloaderConfig.max_retries` defaults to `0`.
- `download_html_page_with_policy()` wraps streaming download attempts and returns either `DownloadResult` or `DownloadFailure`.
- `downloader/__init__.py` exports failure and retry helpers.

## Step 14: Throughput Tuning And Application Assembly

Expose throughput-sensitive settings through `DownloaderConfig` and assemble the downloader pipeline around those values.

Primary tuning knobs:

- `duration_seconds`
- `global_concurrency`
- `per_domain_concurrency`
- `queue_max_size`
- `connect_timeout_seconds`
- `read_timeout_seconds`
- `total_request_timeout_seconds`
- `download_chunk_size_bytes`
- `max_retries`
- `output_dir`

The assembled pipeline is:

1. Seed the URL frontier.
2. Create global and per-domain concurrency limiters.
3. Create the retry policy.
4. For each processed URL, calculate its deterministic storage path.
5. Stream the HTML page to disk.
6. Collect successful downloads and failures separately.
7. Run workers until the configured time window expires.
8. Summarize completed download metrics.

The application layer stays programmatic rather than adding UI or CLI surface. That keeps the assessment focused on throughput behavior and technical decisions.

Code added in this step:

- `downloader/app.py` defines `run_downloader()`.
- `downloader/app.py` defines `run_downloader_with_session()` for testable orchestration.
- `DownloaderRunResult` returns downloads, failures, worker run stats, and summary metrics.
- `downloader/__init__.py` exports the application assembly helpers.

## Step 15: Link Extraction And Discovery

Extract links from downloaded HTML pages and enqueue newly discovered HTML page URLs.

Seed URLs are only the starting point. To maximize downloads during the time window, each completed HTML page should feed the frontier with more candidate pages. The downloader extracts only anchor links:

```html
<a href="...">
```

It intentionally ignores subresource tags such as images, scripts, stylesheets, videos, and sources because those do not represent HTML pages to download.

Discovery rules:

- Parse completed HTML files after successful download.
- Extract only anchor `href` values.
- Resolve relative links against the downloaded page URL.
- Normalize, filter, and deduplicate through `UrlFrontier.enqueue()`.
- Restrict discovered URLs to the domains present in the seed URLs.

The domain restriction keeps the downloader focused on the 4 configured websites and prevents an external link from pulling capacity away from the target domains.

Code added in this step:

- `downloader/links.py` defines `extract_anchor_links()`.
- `UrlFrontier` supports optional `allowed_domains`.
- `run_downloader_with_session()` derives allowed domains from seed URLs.
- Successful downloads are parsed for anchor links and accepted links are added back to the frontier.
- `DownloaderRunResult.discovered_url_count` reports how many discovered links were accepted.
- `downloader/__init__.py` exports `extract_anchor_links()`.

## Step 16: Minimal Runnable Entry Point

Add a small runnable entry point that demonstrates the full downloader pipeline without adding a CLI framework or UI.

The entry point uses 4 seed domains, creates a `DownloaderConfig`, runs the downloader, prints one report block per downloaded page, then prints final summary metrics.

This keeps the assessment focused on the downloader implementation while still making the project easy to execute:

```text
python main.py
```

Code added in this step:

- `main.py` defines 4 seed URLs.
- `main.py` configures duration, global concurrency, per-domain concurrency, and output directory.
- `main.py` calls `run_downloader()`.
- `main.py` prints per-page reports with `format_download_result()`.
- `main.py` prints summary metrics with `format_download_summary()`.

The runner is intentionally minimal. It is not a CLI product surface; it is a thin executable example for the implemented downloader.

## Step 17: Runtime Verification Dependency Pin

Verify the downloader can install and run in the current Python environment.

The local virtual environment uses Python 3.14. The original `aiohttp==3.12.13` pin did not have a compatible wheel for this interpreter and attempted a source build that required Microsoft C++ Build Tools.

The dependency pin was updated to:

```text
aiohttp==3.14.1
```

This version provides a compatible Windows CPython 3.14 wheel and installs without requiring a local C compiler.

Code changed in this step:

- `requirements.txt` now pins `aiohttp==3.14.1`.

Verification commands:

```text
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m compileall downloader main.py
```
