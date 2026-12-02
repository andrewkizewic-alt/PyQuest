# Building and sharing PyQuest for Mac

GitHub's computers build the Mac app, so you can do this from a Windows PC.

## Build it

1. Open the project on github.com and go to the **Actions** tab.
2. Choose **Build PyQuest**, then **Run workflow**.
3. When it's done, open that run. Download **PyQuest-Mac-AppleSilicon** from the bottom of the page.

Apple Silicon means Macs with an M1 chip or newer. Tick **Also build for older Intel Macs** if you need those too.

## Signing (so friends don't get a warning)

You can build without signing to try it out. Macs will warn about an unsigned app. To open it anyway: try to open it once, then go to **System Settings > Privacy & Security** and click **Open Anyway**. A Mac managed by a company may not allow this.

To sign it, add these in the project on github.com, under **Settings > Secrets and variables > Actions**. Type them in yourself. Don't paste them into a chat, an email or a file in this folder.

| Secret name | What it is |
|---|---|
| `MAC_CERT_P12` | Your **Developer ID Application** certificate and its key, saved from Keychain Access as a `.p12` file, then turned into text (see below) |
| `MAC_CERT_PASSWORD` | The password you chose when saving the `.p12` |
| `NOTARY_KEY_P8` | The text inside the `.p8` key file from App Store Connect |
| `NOTARY_KEY_ID` | That key's ID |
| `NOTARY_ISSUER_ID` | The Issuer ID shown above the keys |

To turn the `.p12` into text and copy it, run this in Terminal on the Mac:

```
base64 -i certificate.p12 | pbcopy
```

The `.p8` key comes from App Store Connect, under **Users and Access > Integrations**. You can download it only once, so keep it somewhere safe.

## Sharing with friends

- The download on the Actions page needs a GitHub sign-in. For friends, put the zip on the project's **Releases** page. Everyone can reach that if the project is public.
- Windows friends will probably see "unknown publisher". Apple's certificate only covers Macs.

## Try these on a real Mac

- Is the text a good size?
- Do practice windows (Unit 19) open in front?
- Does **Open in browser** work?
- Does the app open without a warning once it's signed?
