# Family edition

Changes on top of Cardholder PWA: card holders (a filter, no passwords), nearby shops from
OpenStreetMap, brand logos and colours, notes, CSV/JSON export, bulk import.

## Credits and warranty

Written by **Ludovico Papalia** on top of [Cardholder PWA](https://github.com/Quenary/cardholder_pwa) by
Eugene Savin and contributors. MIT license. **Provided "as is"**, without warranty of any kind: the authors
are not liable for data loss, unreadable cards or any other damage.

## Keys and settings

Put them in the `.env` file next to `docker-compose.yml` (copy `.env.example`), then run
`docker compose up -d`. Never commit that file.

| Variable                | What it is for                             | How to get it                                                       | If empty                  |
| ----------------------- | ------------------------------------------ | ------------------------------------------------------------------- | ------------------------- |
| `JWT_SECRET_KEY`        | signs the sign-in sessions                 | `openssl rand -hex 32`                                              | a random one is generated |
| `LOGO_DEV_SECRET_KEY`   | brand search and logo download             | free account on [logo.dev](https://logo.dev), "secret key" (`sk_…`) | manual uploads only       |
| `LOGO_DEV_PUBLIC_KEY`   | previews of search results                 | same page, "publishable key" (`pk_…`)                               | no previews               |
| `CF_ACCESS_TEAM_DOMAIN` | single sign-on                             | Cloudflare Zero Trust, `<team>.cloudflareaccess.com`                | normal login              |
| `CF_ACCESS_AUD`         | checks the token is for this app           | Access application, "Application Audience (AUD) tag"                | normal login              |
| `CF_ACCESS_USERNAME`    | name of the shared account                 | any name                                                            | `famiglia`                |
| `OVERPASS_URLS`         | servers for nearby shops (comma separated) | any Overpass API endpoint                                           | public servers            |

Wikimedia Commons and OpenStreetMap need no key.

## Run

```sh
cp .env.example .env   # fill it in
docker compose up -d --build
```

The app listens on `127.0.0.1:8080`. All keys are configured through environment variables
(see `.env.example`); none belongs in the repository.

- **logo.dev** (`LOGO_DEV_SECRET_KEY`, `LOGO_DEV_PUBLIC_KEY`): without them only manual uploads work.
- **Cloudflare Access** (`CF_ACCESS_TEAM_DOMAIN`, `CF_ACCESS_AUD`): when both are set, anyone allowed
  through Access enters a single shared account. Leave them empty to keep the normal login.
  Never expose the app without Access while they are set.
- **Cloudflare Tunnel** (optional): put `config.yml` and the tunnel credentials in `../cloudflared/`
  and add `--profile tunnel`.

Nearby shops and camera scanning need HTTPS and a proxy that allows geolocation and camera.

## Import

Catima (zip without password, or CSV), Stocard zip, Klarna data export (PDF: card numbers only,
no shop names), Fidme, Voucher Vault, and this app's CSV/JSON. A screenshot of a barcode can also
be read from the scanner.

## Add a card from photos

Up to four photos of one card (front, back, screenshot): the barcode is read with ZXing and the shop
name with a local Tesseract. If logo.dev is configured, up to three words read from the card are
looked up there to tell which one is a shop. The photos a card was made from are kept on the server (in `data/photos`, without
EXIF data) for 30 days by default; Settings changes that from "not at all" to "forever",
or deletes them all. They are not part of `backup.sh`.

**Bulk** (top right menu): one photo per card; "Take photo" opens a camera inside the app: shoot card after card, each read right away.
Photos are reduced on the phone, read and discarded: neither the server nor the app keeps them.

## Backup

`backup.sh` copies the database and logos into `backups/`.

## What was published, and what was not

This branch is the public version of a private household installation.

- **No keys or credentials.** API keys, tokens, tunnel credentials and backup passphrases are not in
  the files or in the history; every key is read from the environment (table above).
- **No personal data.** No e-mail addresses, home addresses, domains, host names, account ids, cards or
  photos. The only name is the author's, in the credits.
- **No third-party logos.** Chain logos are fetched with your own logo.dev key, from a link, or uploaded.
- **One commit** on top of Cardholder PWA 1.20.0, with the original history untouched.

Run your own checks before deploying. The software is provided as is.
