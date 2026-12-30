<p align="center"><img src="appimagevault/data/appimagevault.svg" width="112" alt="AppImage Vault icon"></p>

<h1 align="center">AppImage Vault</h1>

<p align="center"><b>Find, install and update Linux AppImages from GitHub, all in one place.</b></p>

<p align="center"><a href="https://metalmike17.github.io/appimage-vault/">Website</a> · <a href="https://metalmike17.github.io/appimage-vault/#install">Download</a> · <a href="https://metalmike17.github.io/appimage-vault/#support">Leave a tip</a></p>

> **Early beta (version 0.1.1).** Most of the listed apps have not been tried, and AppImage Vault itself
> has had little testing, especially outside CachyOS. Please [read the safety notes](#before-you-install-anything).
>
> AppImage Vault is not an official project of the AppImage team.

![The Discover page, with Vault Picks and starter collections](docs/screenshots/discover.png)

## What is an AppImage?

An app packed into a single file. You don't need your distribution's package manager to install it.
It still depends on parts of your system, so **not every AppImage runs on every Linux computer**.

## What AppImage Vault does

- **Browse thousands of apps.** The included list has more than 9,800, from public GitHub releases.
- **Start somewhere friendly.** Vault Picks and starter collections for everyday use, work, creating and gaming.
- **Search and sort** by category, recent updates, downloads or stars.
- **Install in one place.** Apps go into your `App Images` folder and are added to your app menu.
- **Look after your installs.** Launch, update and remove the apps the store installed. Removing moves
  the file to the Trash.
- **Get help when something looks wrong.** Each app page shows what is known about whether it will run,
  and if an app fails right after you launch it, the store tries to explain why.
- **Choose what you see.** You can hide recognized community builds, preview versions and older releases,
  or show only apps with a download check.

| Browse | App page |
|---|---|
| ![The Browse page with categories](docs/screenshots/browse.png) | ![An app page for LocalSend](docs/screenshots/app-page.png) |

<details><summary>Settings page</summary>

![The Settings page](docs/screenshots/settings.png)

</details>

## Install

Get downloads from the [Releases page](https://github.com/metalmike17/appimage-vault/releases/latest).
You only need **one** file. You don't need the source archives listed there.

| Your system | Download | Install, from the folder with the file |
|---|---|---|
| Arch Linux, CachyOS and similar | `appimage-vault-0.1.1-1-any.pkg.tar.zst` | `sudo pacman -U ./appimage-vault-0.1.1-1-any.pkg.tar.zst` |
| Fedora 44 or newer | `appimage-vault-0.1.1-1.noarch.rpm` | `sudo dnf install ./appimage-vault-0.1.1-1.noarch.rpm` |
| Debian 13, Ubuntu 26.04 | `appimage-vault_0.1.1-1_all.deb` | `sudo apt install ./appimage-vault_0.1.1-1_all.deb` |
| Debian 12, Ubuntu 22.04 or 24.04 | `AppImage-Vault-x86_64.AppImage` | No install needed. See below. |

Then open **AppImage Vault** from your app menu. The packages were tested in clean containers with Arch,
Fedora 44 and 45, Debian 13 and Ubuntu 26.04. Other distributions based on these have not been tested.
To remove it, use `sudo pacman -R appimage-vault`, `sudo dnf remove appimage-vault` or
`sudo apt remove appimage-vault`. New versions don't arrive automatically, so check the Releases page.

If you installed from source before, run `sh install.sh --uninstall` first, so the old copy doesn't take
the new one's place.

### Download the AppImage

For 64-bit Intel or AMD computers.

1. Open the [Releases page](https://github.com/metalmike17/appimage-vault/releases) and download
   `AppImage-Vault-x86_64.AppImage`. You don't need the source archives listed there to use the app.
2. Allow it to run: in your file manager, open the file's **Properties** and allow it to run as a program.
   Or use a terminal in the download folder: `chmod +x AppImage-Vault-x86_64.AppImage`
3. Double-click it, or run `./AppImage-Vault-x86_64.AppImage`.

It uses your computer's own graphics and font libraries, which Linux desktops normally have.

If it doesn't start, run it from a terminal to see the message. If the message mentions FUSE, try
`./AppImage-Vault-x86_64.AppImage --appimage-extract-and-run`.

The download doesn't add AppImage Vault to your app menu, and it doesn't update itself. Releases after 0.1.0
include update information, so AppImage managers and AppImageUpdate can find newer versions. You can also check
the Releases page yourself.

### Or run it from source

**You need:** a 64-bit Intel or AMD Linux computer, Git and Python 3.10 or newer. For its own window, the
store also needs PySide6 with Qt WebEngine. Without them, it opens in your web browser.

On CachyOS or Arch Linux:

```sh
sudo pacman -S --needed git python pyside6 qt6-webengine
```

On other distributions, install the same things with your package manager. Package names differ.

Then:

```sh
git clone https://github.com/metalmike17/appimage-vault.git
cd appimage-vault
sh install.sh
```

Open **AppImage Vault** from your app menu. Don't use `sudo` for `install.sh`; it installs only for you.

- **Update the store:** run `git pull`, then `sh install.sh` again, and restart the store.
- **Remove the store:** run `sh install.sh --uninstall`. Apps you installed with it are kept.

## Before you install anything

- **Listed apps are not safety-reviewed.** An AppImage can do anything your user account can.
- **A download check is not a safety check.** A matching fingerprint only shows that the file arrived intact.
  Some releases have no fingerprint to compare.
- **Stars and downloads don't prove an app is safe.** Open the project page and check who makes it.
- **Community builds** may be packaged by someone other than the app's developer. The store labels the ones
  it recognizes. It will miss some.
- **Review of new submissions is not a safety guarantee.** Later releases are not reviewed again.
- Installing doesn't open the app. The app doesn't run until you launch it.

## Good to know

- **Update checks** for installed apps work without a GitHub login. GitHub limits how many requests you can make
  per hour.
- **The app list** comes with the store and gets older over time. For now, **Refresh app list** needs the
  [GitHub CLI](https://cli.github.com/) and a login (`gh auth login`), and a full refresh can take hours.
- The **Contribute** buttons are not active yet.
- The **Epic Games Launcher** pick opens Epic's own download. Epic's launcher for Linux is a preview made
  for Ubuntu, Debian and Fedora.

## Where the list comes from

GitHub searches, the [AppImageHub feed](https://appimage.github.io/), the public lists in
[komi-store-backend-data](https://github.com/komi-store/komi-store-backend-data) (Apache-2.0), project names
from the [AM catalog](https://github.com/ivan-hc/AM) (GPL-3.0), and projects submitted to this repository.
A project is listed only if a recent GitHub release has a suitable x86_64 AppImage. Only project names are
read from the AM catalog; none of its scripts are run or included.

## Add your app or help out

Developers can submit their own projects. Submissions get automatic checks, and a person decides whether to
add them. Bug reports, testing on other distributions, design and code are welcome too.
See [CONTRIBUTING.md](CONTRIBUTING.md).

## Support AppImage Vault

Every feature is free. If it saved you some time, you can
[leave a tip](https://metalmike17.github.io/appimage-vault/#support). Stars, bug reports and testing on other
distributions help too.

## For developers

```sh
python3 -m unittest discover -s tests                             # tests
sh packaging/build-appimage.sh                                    # build the AppImage (needs podman and gh)
./dist/AppImage-Vault-x86_64.AppImage --self-test                 # check the build
python3 run_scan.py ~/.cache/appimagevault/scan-progress.json     # rebuild the list (needs gh auth login)
```

A scan reuses the release details saved in its progress file. Delete that file for a completely fresh scan.

`.github/workflows/update-app-list.yml` can rebuild the list on GitHub. For now it runs only when started by
hand, and it has not been run yet. Once it works, set `CATALOG_URL` in `appimagevault/config.py` so people can refresh the list
without a login. See [LAUNCH.md](LAUNCH.md) for what is still open.

## License

Copyright (C) 2026 metalmike17. AppImage Vault is free software under the GNU General Public License
version 3 (`GPL-3.0-only`), without any warranty. See [LICENSE](LICENSE) and
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

Listed apps, and their names, icons and screenshots, belong to their owners and have their own licenses
and trademarks. Listing an app does not mean its owner endorses AppImage Vault.
