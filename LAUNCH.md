# AppImage Vault launch checklist

Version 0.1.2 is an early beta, published as a normal release: an AppImage, .deb, .rpm and Arch package,
with the source archives for the software bundled in the AppImage attached.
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

## Automatic list update
"Update app list" scans about 16,000 projects every night. GitHub gives its workflow token a smaller request
allowance than a personal login, so a run takes hours. After changing the scanner, start it by hand without
**Publish** and check the saved artifact. GitHub turns the schedule off after 60 days without repository activity.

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
2. Test the "Update app list" workflow by hand, then publish the first list with it before releasing 0.1.2.
3. Done: the web addresses are set in `appimagevault/config.py`.
4. Test the downloads on real desktops of other distributions. So far they passed an offscreen self-test in
   clean containers, and the AppImage window stayed open on CachyOS. Linux Mint has not been tested.
   For each new release: update the version, run `packaging/build-appimage.sh` and
   `packaging/native/build-packages.sh`, test with `packaging/native/test-package.sh` in clean containers,
   and attach source archives that match the new build. Upload `AppImage-Vault-x86_64.AppImage.zsync` next to
   the AppImage under exactly that name, and publish it as a normal release: update tools skip pre-releases.
5. Write down who handles reports of unsafe listings, and how a listing gets removed.
