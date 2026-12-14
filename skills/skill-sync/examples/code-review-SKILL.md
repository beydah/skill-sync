---
name: code-review
description: Systematic pre-merge code review covering correctness, security boundaries, and automated tests.
license: MIT
compatibility: Cross-agent (agentskills.io v1)
tools:
  - github/get_pull_request
  - github/list_pull_request_files
---

# Code Review

1. Verify edge cases, error handling, and input validation on every changed path.
2. Check for hardcoded secrets, unsafe shell interpolation, and path traversal risks.
3. Confirm unit tests cover every changed branch before approving.
