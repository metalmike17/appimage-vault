// Change these two lines for a new release or a different tip link.
const VERSION = "0.1.1";
const TIP_URL = "https://buy.stripe.com/8x200j5Rp6eC1MugKifEk02";

const BASE = `https://github.com/metalmike17/appimage-vault/releases/download/v${VERSION}/`;
const IN_FOLDER = "Then open a terminal in your downloads folder and run:";
const SYSTEMS = [
  { name: "Ubuntu 22.04 or 24.04", file: "AppImage-Vault-x86_64.AppImage" },
  { name: "Ubuntu 26.04", file: `appimage-vault_${VERSION}-1_all.deb`, run: "sudo apt install" },
  { name: "Debian 13", file: `appimage-vault_${VERSION}-1_all.deb`, run: "sudo apt install" },
  { name: "Fedora 44 or newer", file: `appimage-vault-${VERSION}-1.noarch.rpm`, run: "sudo dnf install" },
  { name: "Arch or CachyOS", file: `appimage-vault-${VERSION}-1-any.pkg.tar.zst`, run: "sudo pacman -U" },
  { name: "Debian 12 or something else", file: "AppImage-Vault-x86_64.AppImage" },
];
const $ = id => document.getElementById(id);

const buttons = SYSTEMS.map(s => {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = s.name;
  b.onclick = () => pick(s);
  $("systems").append(b);
  return b;
});

function pick(s) {
  buttons.forEach((b, i) => b.setAttribute("aria-pressed", SYSTEMS[i] === s));
  $("for").textContent = s.run ? `Package for ${s.name}` : "Runs without installing";
  $("file").textContent = s.file;
  $("get").href = BASE + s.file;
  $("step").textContent = IN_FOLDER;
  $("cmd").textContent = s.run ? `${s.run} ./${s.file}` : `chmod +x ${s.file}\n./${s.file}`;
  $("copy").textContent = "Copy";
  $("thanks").hidden = true;
}

$("get").onclick = () => { $("thanks").hidden = false; };
$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText($("cmd").textContent);
    $("copy").textContent = "Copied";
  } catch {
    getSelection().selectAllChildren($("cmd"));
    $("copy").textContent = "Selected";
  }
};

if (TIP_URL) {
  $("tip").href = TIP_URL;
  $("tip").hidden = false;
  $("tipnote").textContent = "You choose the amount. Stripe handles the payment.";
}
pick(SYSTEMS[0]);
