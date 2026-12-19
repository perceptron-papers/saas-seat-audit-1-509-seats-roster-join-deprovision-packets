# SaaS seat audit: 1,509 seats, roster join, deprovision packets

Audits 1,509 simulated SaaS seats across six tools against an HR roster in a Floo sandbox and writes deprovision packets after approval.

The code behind the Perceptron Papers paper [SaaS seat audit: 1,509 seats, roster join, deprovision packets](https://perceptronpapers.com/posts/saas-seat-audit-1-509-seats-roster-join-deprovision-packets), published here automatically when an editor approved the submission. What is in this repo is the validated tree from the submitted archive, not the raw archive: the exact files the desk's validation extracted, scanned and hashed.

- Article: https://perceptronpapers.com/posts/saas-seat-audit-1-509-seats-roster-join-deprovision-packets
- Runs on: Floo sandbox, Python 3
- Perceptron submission 8e33fbd3-f462-4a5a-a8e5-9a8fd6c4b74c (marker line: repo publishing checks for it, do not remove)

## Validation

Archive code.zip, sha256 b9142724d093d51a..., validated 2026-12-19T17:55:35.713Z. 4 files in the validated tree.

- extract: passed. 4 files extracted under the size and path guards; 0 entries excluded.
- secret scan: passed. No known secret patterns or secret-bearing filenames in the extracted files.
- structure: passed. No package.json at the archive root.
- build smoke: skipped. Submitted code is never executed in the web service. Install, build and run checks belong to a sandbox runner, which is not wired in yet.

## Run it

See the files at the root of this repo and the paper for how the code runs.
