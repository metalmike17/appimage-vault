# AppImage Vault launch checklist

The source code was first posted as an early beta. No AppImage download has been released yet.
Checks below were done on 2026-11-26 and are not legal advice.

## Name
Renamed to **AppImage Vault** on 2026-11-26, to avoid needing a sublicense for the word "Linux".
- Quick checks: no GitHub account or repository with the exact name `AppImageVault` was found, and one web
  search showed no app store by this name.
- Not checked: trademark registers, domains, social media, or whether a GitHub name can be registered.
- The name contains "AppImage", the name of the open-source packaging format. No naming policy was found
  in a quick search. Ask the AppImage project before launch, and say plainly that this store is not an
  official AppImage project.
- Publish as `metalmike17/appimage-vault`.

## Logo
- The Download Safe icon was drawn for this project as simple shapes.
- Not checked: whether it looks like another company's registered logo. Try a reverse image search.

## License for AppImage Vault
Chosen: GPL-3.0 (`GPL-3.0-only`). The text is in `LICENSE`.

## Turn on approval (do this on GitHub, right after creating the repository)
1. Settings > Branches (or Rules): protect the main branch. Require a pull request, require review
   from Code Owners, and require the "Check submission" check. Do not allow force pushes.
2. Settings > Actions > General: require approval for workflows from first-time contributors, and set
   the default workflow permission to read-only.
3. Keep yourself as the only person with write access to begin with.
4. Send a test submission from a second account to confirm the checks run and cannot merge by themselves.
   These workflows have not run on GitHub yet.
5. Set `PROJECT_URL` and `REPORT_URL` in `appimagevault/config.py` to turn on the store's buttons.
   Published copies of AppImage Vault get new submissions' names and icons only when the app itself is updated.

## Check the automatic list update
The store now draws on about 16,000 projects. A full refresh from scratch took hours here, and GitHub
gives its built-in workflow token a smaller request allowance than a personal login. Expect to adjust
the update workflow after its first test run.

## Other people's work
- The packaged AppImage contains Python, Qt, PySide6 and Chromium (through Qt WebEngine).
  Their licenses (including the LGPL for Qt and PySide6) have conditions for redistribution.
  `THIRD-PARTY-NOTICES.md` describes them, and the build copies license files into the AppImage.
  Still open: no legal review, and each AppImage release needs the matching source code to stay
  available (attaching the source archives to the release is the safer choice). `COMPONENTS.md`
  from the build lists the exact versions.
- App names, icons, descriptions and screenshots belong to their projects. Images load from
  GitHub and AppImageHub. Offer owners a way to ask for removal.

## Publishing steps (after the above)
1. Done: the code is on GitHub, without `themes/` or `dist/`.
2. Run the "Update app list" workflow by hand once and check the result. It has never run on GitHub.
   Its daily schedule stays off until then.
3. In `appimagevault/config.py`, set `PROJECT_URL`, `CATALOG_URL` and `REPORT_URL`, then rebuild the AppImage.
4. Test the AppImage on other distributions (for example Ubuntu, Fedora, Linux Mint) with a real desktop.
5. Write down who handles reports of unsafe listings, and how a listing gets removed.
