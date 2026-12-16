# Release JAM DATA Smoldot

Use `v0.2.0` for the first stable release from `JAMdotTech/jamdata-smoldot`.
The Python distribution, Rust packages and browser package share version
`0.2.0`. Use the next available patch in the 0.2 series for later releases.
Keep the existing Python imports and browser methods.

## Select the commit

1. Open a pull request against [development](https://github.com/JAMdotTech/jamdata-smoldot/tree/development).
   Check the version in the Python project, both native crates, the browser
   package and their lockfiles. Review the [changes since v0.1.3](https://github.com/JAMdotTech/jamdata-smoldot/compare/v0.1.3...development)
   again after merging.
2. Check both JAM workflows on the pull request. After merge, record the
   full commit SHA on `development`. Use the successful **push** runs for
   this exact SHA from [Collector Python wheel](.github/workflows/python-wheel.yml)
   and [JAM browser bundle](.github/workflows/observatory-browser.yml).
   Both workflows watch the release metadata paths. Tag creation does
   not start these builds.
3. Check that the release tag is still available. Stop if the tag already
   exists, a test failed, or the two runs refer to different commits.
   The upstream deployment workflow is unrelated to these artifacts.

## Verify the downloads

Keep the original ZIPs from the Actions run summaries. Record their
artifact IDs, SHA-256 digests, run URLs and run attempts. Compare the
downloaded ZIP bytes to the reported digests before extraction.

| Actions artifact name | Contents to verify |
| --- | --- |
| `collector-wheel-windows-x64-<SHA>` | Windows x64 wheel and provenance |
| `collector-wheel-linux-x64-<SHA>` | Linux x64 wheel and provenance |
| `collector-wheel-macos-arm64-<SHA>` | macOS ARM64 wheel and provenance |
| `observatory-browser-<SHA>` | Complete browser release ZIP |

For each wheel, extract the archive to a separate directory. Match its
filename and SHA-256 to `provenance.json`. Check the source commit, native
lock digest and successful tests on CPython 3.12, 3.13 and 3.14. Preserve
each runner's wheel filename, including its platform tag. The files start
with `jam_explorer_jam_client-0.2.0-cp312-abi3-`.

Rename the original browser ZIP to `jamdata-smoldot-browser-0.2.0.zip`.
Repacking it changes its digest. Verify these five root entries only.

- `client.mjs`, `client.wasm`, `client.version`, `LICENSE`
- `SHA256SUMS` with the four corresponding SHA-256 values

Check the licence against the fork's `LICENSE`. The version file must
contain the lowercase SHA-256 of the concatenated JavaScript and
WASM bytes, in that order, with one LF after the hex digest. Check all four member
digests again after testing the unpacked bundle.

## Assemble a draft

1. Prepare `THIRD-PARTY-NOTICES.zip` for the final commit. Check the
   package index against the wheel inventories and the locked browser
   dependencies. Preserve the attribution files and point the index to
   the final source revision and both acceptance runs.
2. Assemble `release-manifest.json` using the previous release's schema.
   Record the tag, branch, fork SHA, both run URLs and attempts, the three
   wheel provenance records and artifact digests, and the browser ZIP
   digest, four member digests and client fingerprint.
3. Generate an outer `SHA256SUMS` over the three wheels, browser ZIP,
   notices ZIP and manifest. This is separate from the checksum file
   inside the browser ZIP. Exclude local rehearsal outputs.
4. Save a draft [GitHub release](https://github.com/JAMdotTech/jamdata-smoldot/releases/new)
   for `v0.2.0` at the exact tested commit. Use the title
   **jamdata-smoldot v0.2.0**. Attach all seven files including the outer
   checksum file. Include both Actions run links in the release notes.
5. Check the tag target, download the draft assets and compare all hashes.
   Publish only after review. Verify the public downloads in an empty
   cache before updating the Explorer and Harvester pins.
