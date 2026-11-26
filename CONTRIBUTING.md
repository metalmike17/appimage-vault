# Contributing to AppImage Vault

AppImage Vault is open source under the [GPL-3.0](LICENSE). Contributions to this project are accepted
under the same license. Submitting your app does **not** change your app's own license.

## Add your app

Your project needs to be public on GitHub, not archived, with an x86_64 `.AppImage` file attached
to a recent release.

1. Fork this project.
2. Add one file in `appimagevault/data/community/apps/`, named after your project in lower case with two
   underscores between owner and project. For `Jane/Cool-Tool` that is `jane__cool-tool.json`:

   ```json
   {
     "repo": "Jane/Cool-Tool",
     "name": "Cool Tool",
     "description": "One honest line about what your app does.",
     "category": "Utilities",
     "beta": false,
     "submitted_by": "Jane"
   }
   ```

   `beta` and `submitted_by` are optional. `submitted_by` must be your own GitHub user name. If it is
   also the account that owns the project, the app page says it was submitted by the developer.

   Categories: Games, AI, Media, Graphics, Developer, Internet, Office, Security, System, Education,
   Utilities.
3. Optional: add your icon as `appimagevault/data/community/icons/jane__cool-tool.svg` or `.png`
   (at most 200 KB; an SVG may not contain scripts or outside links).
4. Open a pull request.

Prefer a form? Open a new issue and choose **Add my app**.

To test your files first:

```sh
printf '%s\n' appimagevault/data/community/apps/jane__cool-tool.json > /tmp/changed.txt
python3 tools/check_submission.py --pr-dir . --changed /tmp/changed.txt --author YOUR_GITHUB_NAME
```

(The online check uses your `gh auth login`.)

## What happens next

Automatic checks look at your files and your GitHub releases. They never run your app. A person then
reviews the request. Nothing is added automatically, and there is no promised review time.

**Approval is not a safety review.** Later releases of a listed app reach the store on the next list
update without a new review. A listing can be removed at any time.

## Rules

- Submit only your own project, or one whose owners allow you to submit it.
- No malware, hidden data collection, cryptocurrency mining, or software that harms users or others.
- No pretending to be another project, company or person, in the name, icon or description.
- Describe the app honestly. No advertising or ratings claims in the description.
- Use only names and images you have the right to use.
- Keep beta software marked as beta.

## Help build AppImage Vault

Bug reports, code, design, testing on other Linux systems and plainer wording are all welcome.
Open an issue before a large change. Run the tests before a pull request:

```sh
python3 -m unittest discover -s tests
```

Every change needs the project owner's approval.

## For the maintainer: reviewing a request

1. Read the check results. **If the change touches `.github/`, `tools/` or the scanner, a passing
   check proves nothing**: read every line.
2. If ownership is not confirmed, ask for proof, such as a change or issue in the app's own repository.
3. Visit the project. Look at its source, releases, age and issues. Compare name and icon with
   well-known apps.
4. Merge to approve, or close with a reason.

For a form request, create the file from the answers yourself after the same review.

**To remove or block a listing**, add it to `appimagevault/data/community/blocklist.json`:

```json
{"blocked": [{"repo": "owner/project", "reason": "short, factual reason"}]}
```

The file is public, so keep reasons factual. Blocking removes the listing in the next published list
and app update. It does not uninstall copies people already have.
