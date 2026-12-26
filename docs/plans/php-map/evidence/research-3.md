# research-3: PHPStan release-signing key
<!-- sf-research result, 2026-11-11; saved by the main agent from the returned report -->

Verdict: UNKNOWN

The evidence strongly points to yes, but PHPStan never says so in writing. I found no PHPStan page, README or docs that states a release-signing key or its fingerprint, and no PHPStan verification instructions. The key ID `51C67305FFC2E5C0` is tied to PHPStan by two maintainer-controlled sources: the release workflow, and the GPG key registered on GitHub to the `phpstan-bot` account. The full 40-hex fingerprint appears only on keys.openpgp.org, and no PHPStan source links to that entry. The entry shows no verified identity.

Question: is the OpenPGP key with fingerprint `CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0` (key id `51C67305FFC2E5C0`) the key PHPStan publishes for signing its release phars, as used for `phpstan.phar.asc` in the GitHub release 2.3.5 of phpstan/phpstan (signature created 2026-11-03)?

Decision: which fingerprint the PHP map records as PHPStan's release-signing key for C40's `.asc` check.

Gap: PHPStan does not publish a signing-key statement or a full fingerprint. The link from the 40-hex fingerprint to PHPStan rests on three things:
- the 64-bit key ID matches;
- the workflow's secret name (`GPG_PHPSTANBOT_*`);
- `phpstan-bot`'s GitHub-registered key.

I did not check the issuer of the 2.3.5 `.asc` myself. The "Verified" mark on GitHub covers the release commit, not the `.asc`.

Recommendation for C40: record `CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0`. Describe it as "the phpstan-bot key (ondrej+phpstanbot@mirtes.cz), as registered on GitHub to `phpstan-bot` and used by `phpstan-src`'s `phar.yml`", not as "PHPStan's published key". Take the key from `https://github.com/phpstan-bot.gpg` rather than from keys.openpgp.org. First run the settling check below.

## Findings

1. **The release workflow signs the phar with the phpstan-bot key.** Source: phpstan/phpstan-src, branch `2.3.x`, `.github/workflows/phar.yml`, fetched 2026-11-11 (https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/.github/workflows/phar.yml).
   - Quoted lines: `gpg_private_key: ${{ secrets.GPG_PHPSTANBOT_PRIVATE_KEY }}`, `GPG_ID: ${{ steps.import-gpg.outputs.fingerprint }}`, `gpg --command-fd 0 --pinentry-mode loopback -u "$GPG_ID" --batch --detach-sign --armor` (writes `phpstan.phar.asc`), and `gpg --verify phpstan.phar.asc`. The `2.1.x` branch has the same lines.
   - Method: documented (CI config). The fingerprint itself is a secret, so it is not in the file.
   - Why it matters: it shows the signer is the phpstan-bot key.
2. **phpstan-bot's GitHub-registered key has the key ID `51C67305FFC2E5C0`.** Source: GitHub API `https://api.github.com/users/phpstan-bot/gpg_keys`, fetched 2026-11-11.
   - Fields: `"key_id": "51C67305FFC2E5C0"`, `"emails": [{"email": "ondrej+phpstanbot@mirtes.cz", "verified": true}]`, `"created_at": "2023-03-12T13:11:41.000Z"`, `"expires_at": null`, `"can_sign": true`, `"revoked": false`.
   - It has one subkey, `74E8B72E3DD0895B`, with `can_sign: false`.
   - The armoured key is at https://github.com/phpstan-bot.gpg.
   - Method: observed.
   - Why it matters: it names the owner as phpstan-bot, an address under Ondřej Mirtes's domain (mirtes.cz). Mirtes is PHPStan's author. It also ties the 64-bit ID to PHPStan's bot account.
3. **The 2.3.5 release comes from phpstan-bot and its commit is signed with this key ID.**
   - The GitHub API (`/repos/phpstan/phpstan/releases/tags/2.3.5`) gives `published_at` "2026-11-03T12:17:04Z", `target_commitish` "2.3.x" and author `phpstan-bot`. The assets are `phpstan.phar` (`sha256:4b3ed785…4324b`) and `phpstan.phar.asc` (`sha256:1de22125…bb77a`).
   - The release page (https://github.com/phpstan/phpstan/releases/tag/2.3.5) says "Immutable release". For commit `645a1bd` it shows "Verified … GPG key ID: 51C67305FFC2E5C0".
   - Method: observed.
   - Why it matters: the same key is in use on the release date. This is the commit signature, not the `.asc` issuer.
4. **keys.openpgp.org holds the full fingerprint, with no identity.** Source: https://keys.openpgp.org/search?q=51C67305FFC2E5C0 and `?q=CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0`, fetched 2026-11-11.
   - The page says "We found an entry for 51C67305FFC2E5C0", and the entry is `CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0`. No user ID is shown (an unverified email).
   - Method: observed.
   - Why it matters: this is the only place the 40-hex value appears, and nothing from PHPStan links to it. It is not a primary PHPStan source.
5. **PHPStan does not document how to verify the phar.**
   - https://phpstan.org/user-guide/getting-started only says "download the latest PHAR and just use that", with nothing about signatures.
   - The phpstan/phpstan README (`2.1.x`) has no GPG or signature text. The repo listing shows only the files `phpstan.phar.asc` and `.phar-checksum`.
   - A site search of phpstan.org for signature or GPG returned no phpstan.org pages.
   - Method: observed (absence).
   - Why it matters: there is no "published key" statement to cite.

## Conflicts

The key has changed over time. A 2020 AUR comment on `phpstan-bin` (https://aur.archlinux.org/packages/phpstan-bin) is a secondary source, read only through a search summary. It suggests importing key ID `CF1A108D0E7AE720` from keys.openpgp.org, and another user reported an expired-key warning. The phpstan-bot key was created on 2023-03-12. Older phars (before about March 2023) were likely signed by a different key, so C40's single fingerprint should be scoped to the release range it was checked against. I could not read the AUR PKGBUILD's `validpgpkeys`; the page returned an Anubis "Access Denied".

## Settling check

This is a local check, not run here because the packet is read-only:
1. Run `gpg --show-keys --with-fingerprint` on the key from `https://github.com/phpstan-bot.gpg`. Confirm the primary fingerprint is `CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0`.
2. Import that key into a scratch `GNUPGHOME` and run `gpg --verify phpstan.phar.asc phpstan.phar` on the 2.3.5 assets, whose digests are listed in finding 3. Confirm the issuer fingerprint matches.

If both pass, the strongest available answer is "yes, it is the key PHPStan's bot account publishes on GitHub". PHPStan still has no documentation saying so.

Omitted: 2 (the PHPUnit and phar.io general-verification pages; the box-project phar-signing docs). None of them is about PHPStan.

Limitations:
- PHPStan publishes no key statement, so the answer rests on the workflow secret names, the GitHub account key and a 64-bit key-ID match.
- The 40-hex fingerprint comes only from keys.openpgp.org, which shows no identity.
- I did not decode the `.asc` issuer or the GitHub key's full fingerprint. Doing so needs local gpg, which is outside the packet's read-only bounds.
- WebFetch output passes through a summarising model. Short quoted strings (key IDs, fingerprints, digests) were checked against the request where they overlap, but they are not byte-exact page captures.

Sources:
- [phpstan-src phar.yml (2.3.x)](https://raw.githubusercontent.com/phpstan/phpstan-src/2.3.x/.github/workflows/phar.yml)
- [phpstan-src phar.yml (2.1.x)](https://raw.githubusercontent.com/phpstan/phpstan-src/2.1.x/.github/workflows/phar.yml)
- [phpstan-bot GPG keys (GitHub API)](https://api.github.com/users/phpstan-bot/gpg_keys)
- [phpstan-bot.gpg](https://github.com/phpstan-bot.gpg)
- [phpstan/phpstan release 2.3.5](https://github.com/phpstan/phpstan/releases/tag/2.3.5)
- [Release 2.3.5 API](https://api.github.com/repos/phpstan/phpstan/releases/tags/2.3.5)
- [keys.openpgp.org search by key ID](https://keys.openpgp.org/search?q=51C67305FFC2E5C0)
- [keys.openpgp.org search by fingerprint](https://keys.openpgp.org/search?q=CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0)
- [phpstan.org getting started](https://phpstan.org/user-guide/getting-started)
- [phpstan/phpstan repository](https://github.com/phpstan/phpstan)
- [AUR phpstan-bin](https://aur.archlinux.org/packages/phpstan-bin)
