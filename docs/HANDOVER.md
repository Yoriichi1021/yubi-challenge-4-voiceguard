# Release handover

The selected local branch is `submission-final`. Its implementation is `68f3ea8d996aa983bd990334676824c24cbe184c`. The subsequent submission commit updates documentation and compact evidence. Resolve the release tag `voiceguard-submission-final` for the exact checkout SHA. The candidate's operational deadline is 5 December 2026, 14:00 IST. Target delivery is before 11:00 IST.

## Candidate publication checklist

1. From the repository root, run the PowerShell checks below. The remote list was empty at freeze. Add the stated URL once, only if the remote list is still empty. If an origin exists, inspect it before publishing.
2. Publish just the selected branch to `main`. If the push is rejected, inspect the remote history and stop before changing it. Compare the remote branch SHA with the local release tag.
3. For private evaluation, grant the coordinator-designated accounts access, including the automated evaluator identity if required. Ask a designated reviewer to open the exact commit or verify a read-only checkout using their own account. Private access limits exposure to authorized readers, who can still copy the source.
4. If public access is required, set visibility personally when ready, then open the commit and report in a signed-out session. Verify that GitHub's default branch is `main`.
5. Send the coordinator the candidate details, repository URL and exact final 40-character SHA. Retain the tagged checkout and local archive. Keep the published branch frozen.

```powershell
git branch --show-current
git status --short --branch
git show --no-patch --format=fuller HEAD
$frozen = git rev-parse 'voiceguard-submission-final^{commit}'
if ((git branch --show-current) -ne 'submission-final' -or (git status --porcelain) -or (git rev-parse HEAD) -ne $frozen) { throw 'Release checkout mismatch' }
git remote -v
git remote add origin https://github.com/Yoriichi1021/yubi-challenge-4-voiceguard.git
if ($LASTEXITCODE -or (git remote get-url --push origin) -ne 'https://github.com/Yoriichi1021/yubi-challenge-4-voiceguard.git') { throw 'Check origin' }
git push -u origin submission-final:main
if ($LASTEXITCODE) { throw 'Push failed' }
$remoteLine = git ls-remote --exit-code origin refs/heads/main
if ($LASTEXITCODE -or ($remoteLine -split '\s+')[0] -ne $frozen) { throw 'Remote SHA mismatch' }
$frozen
```

To reproduce the tracked-source ZIP outside the repository, use a fresh output filename and `git archive --format=zip --prefix=VoiceGuard/ --output=../VoiceGuard-submission-final.zip voiceguard-submission-final`.

## Coordinator clarification

“The tracked report identifies the tested implementation commit. The coordinator message identifies the final documentation-and-evidence commit to check out. Embedding that final commit's own hash in its tracked report would change the hash. Please confirm whether these two explicitly labeled SHAs satisfy the header convention.”

No coordinator approval of this convention has been supplied. Reviewer access and submission are candidate-controlled. [Release evidence](../results/final/release.json) · [Defense guide](TECHNICAL_DEFENSE.md) · [Mandate review](ASSIGNMENT_COMPLIANCE.md)
