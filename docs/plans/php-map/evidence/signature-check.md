# Signature check: phpstan.phar 2.3.5 (C40, C70)

2026-11-11, run by the main agent after the user's Gate 3 answer to Q20 (C70). GnuPG 2.5.24 was installed with `HOMEBREW_NO_AUTO_UPDATE=1 brew install gnupg`.

## Inputs

- `phpstan.phar` sha256 `4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b`.
- `phpstan.phar.asc` sha256 `1de22125124bb7cf112beef3cec10807a69056deead440d6ffc7599d859bb77a`.
- Both are the release 2.3.5 assets that probe-3 downloaded, byte-identical through `gh` and through credential-free `curl` (evidence/probe-3.md, Setup).
- The key came from `curl -s --proto '=https' --netrc-file /dev/null -o phpstan-bot.gpg https://github.com/phpstan-bot.gpg`, file sha256 `42fd7a227cdce48565b47b0946603c5c8095e2e5dd35d598929b2286378cc501`.

## Commands, run in a scratch `GNUPGHOME` (0700, outside the repository)

    gpg --batch --show-keys --with-fingerprint --with-subkey-fingerprints phpstan-bot.gpg
    gpg --batch --import phpstan-bot.gpg
    gpg --batch --status-fd 1 --verify phpstan.phar.asc phpstan.phar

## Results

- Key: `pub rsa4096 2023-03-12 [SC]`, fingerprint `CA7C 2C7A 30C8 E8E1 274A 8476 51C6 7305 FFC2 E5C0`, uid `PHPStan Bot <ondrej+phpstanbot@mirtes.cz>`. One encryption subkey, `143E36D5C2F10F65F29BD83374E8B72E3DD0895B`.
- Verify status lines:
  - `[GNUPG:] GOODSIG 51C67305FFC2E5C0 PHPStan Bot <ondrej+phpstanbot@mirtes.cz>`
  - `[GNUPG:] VALIDSIG CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0 2026-11-03 1793707833 0 4 0 1 10 00 CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0`
  - `[GNUPG:] TRUST_UNDEFINED 0 pgp`. The key is not certified by a key we trust; its link to PHPStan is the bot account and the release workflow (evidence/research-3.md).
- The signature was made 2026-11-03 13:10:33 CET, which matches the release's `published_at` of 12:17 UTC.

## Verdict

The pinned `phpstan.phar` carries a good signature from the key `CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0`, which is the key registered to the `phpstan-bot` GitHub account. `phar.lock` records this fingerprint with C70's wording. The check is made once at pin time; later runs check the two sha256 pins.

## Limits

The trust anchor is GitHub's account key listing. PHPStan publishes no key statement (research-3), so a compromise of the bot account together with the release would pass this check.
