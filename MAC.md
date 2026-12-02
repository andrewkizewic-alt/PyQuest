# Building and sharing PyQuest for Mac

GitHub's computers build the Mac app, so you can do this from a Windows PC.

## Build it

1. Open the project on github.com and go to the **Actions** tab.
2. Choose **Build PyQuest**, then **Run workflow**.
3. Tick **Put the installers in a draft release**, then start it.
4. When it's done, open the **Releases** page. Only you can see the draft. Try the installers, then click **Edit** and **Publish release**.

To release a new version later, raise the number in `pyquest/__init__.py` first.

Apple Silicon means Macs with an M1 chip or newer. Tick **Also build for older Intel Macs** if you need those too.

## Signing (so friends don't get a warning)

Without signing, a Mac blocks the installer. To open it anyway: try to open it once, then go to **System Settings > Privacy & Security** and click **Open Anyway**. A Mac managed by a company may not allow this.

You can set up signing from this PC. It needs a paid Apple Developer account, and you must be the account holder.

1. Run `python tools/apple_certificates.py request`. It makes two request files in the `PyQuest-signing` folder in your user folder.
2. On Apple's [certificates page](https://developer.apple.com/account/resources/certificates/add), make a **Developer ID Application** certificate. Upload `PyQuest.certSigningRequest`, then download the certificate.
3. Do the same for **Developer ID Installer**, with `PyQuest-Installer.certSigningRequest`.
4. Run `python tools/apple_certificates.py finish`. It saves both on GitHub as secrets.
5. In App Store Connect, go to **Users and Access > Integrations > App Store Connect API**. Make a team key with **Developer** access and download it. Apple lets you download it only once.
6. Run `python tools/apple_certificates.py notary` and paste in the Issuer ID from that page.

Keep the `PyQuest-signing` folder private and backed up. Never put it in the project, an email or a chat.

## Sharing with friends

- Send them the link to the **Releases** page. They don't need a GitHub account.
- Windows friends will probably see "unknown publisher". Apple's certificates only cover Macs.

## Try these on a real Mac

- Is the text a good size?
- Do practice windows (Unit 19) open in front?
- Does **Open in browser** work?
- Does it install and open without a warning once it's signed?
