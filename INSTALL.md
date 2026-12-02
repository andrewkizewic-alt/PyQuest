# Install PyQuest

PyQuest is a free app for learning Python. You don't need to install Python.

## Mac (M1 or newer)

1. Download **[PyQuest-Mac-AppleSilicon.pkg](https://github.com/andrewkizewic-alt/PyQuest/releases/latest/download/PyQuest-Mac-AppleSilicon.pkg)**.
2. Open it and follow the steps.
3. Open **PyQuest** from your Applications folder.

Not sure which Mac you have? Choose the Apple menu, then **About This Mac**. It should say **Apple M1** or a higher number.

## Windows

1. Download **[PyQuest-Setup.exe](https://github.com/andrewkizewic-alt/PyQuest/releases/latest/download/PyQuest-Setup.exe)**.
2. Open it. If Windows says the publisher is unknown and you trust this download, click **More info**, then **Run anyway**.
3. Open **PyQuest** from the Start menu.

## On a work computer

Follow your company's rules for installing apps. If your Mac asks for an administrator password you don't have, ask your IT team.

To check that the Mac installer is genuine, run this in Terminal:

```
pkgutil --check-signature ~/Downloads/PyQuest-Mac-AppleSilicon.pkg
spctl --assess --type install --verbose=2 ~/Downloads/PyQuest-Mac-AppleSilicon.pkg
```

The first should name a **Developer ID Installer** certificate ending in **(6PTL7D4Q24)**. The second should say **accepted** and **Notarized Developer ID**. If either one doesn't, don't install it.
