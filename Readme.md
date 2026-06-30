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
