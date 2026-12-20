# Mariachii-Events

Seasonal celebrations and surprise portraits for Mariachii.

## For friends and fellow devs

Open **Profile** and use **L1** or **R1** to find **Special Reward - Friends**. Choose a portrait with the D-pad and press **Cross** to keep it. The collection is permanent and available as soon as the pack downloads.

## Christmas

Visit Home from **December 1 through January 5** with the pack installed to collect your gift. Each player keeps their portraits after the decorations disappear. The dates follow your console’s local time.

## How to get the pack

Home downloads the pack in the background when you’re online. **Settings → Graphics & Display → Download events** is on by default. It works independently of game artwork downloads. **Offline mode** pauses updates and keeps your downloaded portraits available.

Once the pack is complete, Mariachii checks for updates once a day while Home is open. It only downloads new or damaged images. No account or game library is needed.

<details>
<summary>Offline installation and verification</summary>

Use Python 3 with Pillow and cryptography. In a checkout of this repository, run the following command.

```sh
python3 tools/events.py --stage out/data/mariachii
```

Copy the resulting `out/data/mariachii/events/` directory to `/data/mariachii/events/` on the console with Mariachii closed. To check the feed without copying files, run `python3 tools/events.py`.

GitHub Pages serves the signed manifest and still PNGs from the `docs/` folder on `main`. Mariachii checks the manifest against its built-in public key and verifies every image against its SHA-256 digest before switching to the new pack.

</details>

<details>
<summary>Maintaining the feed</summary>

Keep each tribute square (128–1536 px), the Christmas sheet exactly 1536 × 1024 (six columns, four rows), and each still PNG at or below 5 MiB. Keep the order of existing tributes and seasonal cells stable. Coordinate new portrait slots with the client’s Friends list before publishing a larger pack.

Update `calendar.json` and increase its revision. Run `python3 tools/events.py --sign` on the signing machine, then run the verification command again. Review the files before publishing. Keep the private signing key outside this repository. Changing the public key requires updating the pinned verifier in Mariachii.

</details>

## License

The [GPLv3 license](LICENSE) covers the software in this repository. Mariachii is an independent project. The portraits are fan tributes. All third-party characters and trademarks belong to their respective owners.
