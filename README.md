# Duplicate File Finder

Compare file contents locally and review duplicates without uploading or deleting anything.

[![Tests](https://github.com/Uday-deshmukh1/duplicate-file-finder/actions/workflows/tests.yml/badge.svg)](https://github.com/Uday-deshmukh1/duplicate-file-finder/actions/workflows/tests.yml)

**Free locally · No API keys · No subscription · No login · Python standard library**

## Preview

![Application screenshot using example data](docs/screenshot.png)

## The problem

Downloads and backups often contain identical files with different names. Filename matching misses them. Grouping files by size before SHA-256 hashing finds duplicate content while avoiding unnecessary reads.

This is a focused portfolio mini project built around that practical problem. It does not claim production adoption or customer results.

## Features

- Choose multiple files; contents stay in your browser.
- Filter candidates by size before SHA-256 hashing.
- Review duplicate groups and potential redundant bytes.
- Export a JSON report without moving or deleting originals.
- Use a chunked Python CLI scanner for large folders.

## Quick start

Install Python 3.11 or newer. No pip install, npm install, environment file or account is required.

```bash
git clone https://github.com/Uday-deshmukh1/duplicate-file-finder.git
cd duplicate-file-finder
python app.py
```

Open **http://127.0.0.1:8000**. On Windows, use `py` instead of `python` if needed; macOS/Linux may use `python3`. Stop with **Ctrl+C**.

To run several projects at once, choose different ports:

```bash
python app.py --port 8005
```

After installing Python and downloading the repository, the app works without an internet connection. All interface assets are local.

## Two-minute walkthrough

Choose two text files with identical text and a third with different text. Scan, inspect the group and download a report. Run the CLI against a temporary folder to compare results.

### Command-line scan

```bash
python scanner.py "path/to/folder"
```

The CLI recursively scans regular files, skips symlinks and directory junctions, deduplicates hard links, hashes in 1 MB chunks and reports unreadable or changed files. It never deletes anything. Save reports outside the scanned folder.

## Tech stack

| Layer        | Technology                    | Reason                                         |
| ------------ | ----------------------------- | ---------------------------------------------- |
| Interface    | HTML, CSS, vanilla JavaScript | Responsive interface without a build step      |
| Local server | Python http.server            | Lightweight loopback-only demo                 |
| Storage      | Browser memory for reports    | No file contents leave the browser             |
| Testing      | Python unittest               | No additional test dependency                  |
| Automation   | GitHub Actions                | Windows/Linux and Python 3.11/3.13 test matrix |

## Architecture and decisions

The browser loads files from `static/`. `app.py` serves an allowlist of assets and a JSON API. `project.py` contains domain rules and database schema. `validation.py` provides input checks. SQL values are parameterized and writes run inside a transaction.

The local server checks Host and Origin headers and requires a per-process token for mutations. This supports a personal local workflow; the Python development server is not intended for public hosting.

Browser scanning uses Web Crypto SHA-256 and never sends file contents to the server. The separate scanner.py module provides recursive filesystem scanning. No scan data is stored in the server database.

## Folder structure

```text
app.py                 Local HTTP server and transaction boundary
project.py             Domain operations and schema
validation.py          Input validation helpers
static/
  index.html           Page and forms
  style.css            Responsive and print styles
  app.js               Browser interactions
tests/
  test_app.py          Domain and HTTP regression tests
.github/workflows/
  tests.yml            Automated cross-platform checks
.gitignore             Excludes databases and caches
README.md
```

scanner.py is also included for recursive command-line scans.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests cover the core domain workflow, invalid inputs, HTTP loading, foreign origins, missing write tokens and malformed JSON. Each test uses temporary storage and leaves personal application data untouched. Tests reduce regressions; they do not establish that every possible bug is absent.

## Data and backup

Reports live in browser memory until exported. Refreshing clears the report. Filenames and CLI paths can be personal: review exported JSON before sharing.

## Interview discussion points

Hashing, candidate filtering, memory tradeoffs, progress feedback and filesystem error handling.

Demonstrate the main workflow, show one failure case, walk through a test, and explain the tradeoffs. Read and understand the implementation before presenting it as part of your portfolio.

## Scope and limitations

Browser mode accepts individual files up to 100 MB each. Use the CLI for recursive folders and larger files. SHA-256 matches are practical evidence, not mathematical proof against collisions. Potential redundant bytes are logical size, not guaranteed recoverable disk space. No deletion feature.

This is a personal, local application. It has no cloud synchronization, accounts, telemetry or paid integrations. Source code deliberately has no explanatory comments; design explanations live in this README.

## Troubleshooting

- Port occupied: use `--port 8010` and open the printed address.
- Forbidden response: use the exact `http://127.0.0.1:PORT` address.
- Save asks you to refresh: the server restarted; reload to get the new token.
- Storage unavailable: check disk space and write access to the data folder.
- Python missing: install Python 3.11+ and restart your terminal.

## Possible next steps

Extend this project only after understanding the core workflow. Useful next steps include editing workflows, import/restore features and additional browser regression coverage. Public multi-user hosting would require a different server, authentication, authorization and deployment design.
