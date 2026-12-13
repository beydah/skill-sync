---
name: code-review
description: Systematic pre-merge code review covering correctness, security boundaries, and automated tests.
tools:
  - github/get_pull_request
  - github/list_pull_request_files
---

# Code Review

1. Verify boundary conditions, error handling, and input validation on all changed paths.
2. Check for hardcoded secrets, unsafe shell interpolation, and path traversal risks.
3. Confirm unit tests cover every new branch and run cleanly before approval.
