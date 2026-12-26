# Research 2: PHP security-lint suppression markers (php-map C8)

Gathered by `sf-research` on 2026-11-11 (verdict ANSWERED). That agent has no write tool, so the main agent wrote this file from its returned findings, unchanged. The decision it serves is C8 in `02-architecture.md`.

Verdict: ANSWERED

Question: Which security-linter suppression marker counts as the PHP map's recall "floor"? This covers (1) which PHP security linters have an inline suppression marker, and its exact syntax; (2) whether each marker names the rule and which line it covers; (3) which markers name PHP built-ins; (4) whether phpcs-security-audit is maintained, and its latest release.
Decision: php-map C8, the floor marker for PHP recall.
Answer: Use PHP_CodeSniffer's `phpcs:ignore` / `phpcs:disable`, but only when the comment names a code (or sniff) from a fixed key list whose sniff fires on PHP built-ins. That list comes mostly from WordPress Coding Standards (WPCS) and a few PHPCS core sniffs. This is the only family where the marker names a check tied to one built-in function, or a small fixed set of them, and that is in active maintenance. `@psalm-suppress Tainted*` and `nosemgrep: php.lang.security.*` are possible secondary keys. Exclude `NOSONAR`, a bare `phpcs:ignore`, `@phpstan-ignore-line`, Progpilot and, in practice, phpcs-security-audit. Details and caveats follow.

## 1–2. Markers, exact syntax, whether they name a rule, and which line they cover

| Tool (version, date) | Marker syntax | Names the check? | Line covered |
|---|---|---|---|
| PHP_CodeSniffer (latest 4.0.4 and 3.13.6, both 2026-08-06) | `// phpcs:ignore <Std.Cat.Sniff[.Code]>[, …] [-- note]`; `// phpcs:disable <codes>` … `// phpcs:enable [<codes>]`; `// phpcs:ignoreFile` | Optional. Codes take the form `Standard.Category.Sniff.ErrorCode`, and naming only the sniff or category also works. Without a list, everything is silenced. `phpcs:ignoreFile` cannot name sniffs. | `phpcs:ignore` alone on a line covers that line **and the next**. After code, it covers only its own line. `disable`/`enable` covers a block in that file. |
| PHPCS legacy | `@codingStandardsIgnoreLine`, `@codingStandardsIgnoreStart/End`, `@codingStandardsIgnoreFile` | No | Deprecated in 3.2.0 and **removed in 4.0**. |
| WPCS (latest 3.4.1, 2026-07-27; needs PHPCS ≥ 3.13.5) | Uses PHPCS's `phpcs:ignore`/`disable`. Its own old "whitelist" comments were deprecated in 2.0.0-RC1 and removed in 3.0.0. | Yes, through the codes (see section 3). | Same as PHPCS |
| phpcs-security-audit | PHPCS markers. The standard's name is `Security`, so codes look like `Security.BadFunctions.SystemExecFunctions.WarnSystemExec` or `ErrSystemExec`. | Yes, but the codes are per function family, not per function. | Same as PHPCS |
| Psalm (latest 7.3.0, 2026-11-11) | `@psalm-suppress <IssueName>` in a function docblock, or `/** @psalm-suppress X */` just above a statement. `@psalm-suppress all` is allowed. | Names an issue type. The taint types are TaintedCallable, Cookie, Custom, Eval, Extract, File, Header, Html, Include, Input, Ldap, LlmPrompt, Nosql, Shell, Sleep, Sql, SSRF, SystemSecret, TextWithQuotes, Unserialize, UrlComponent, UrlPath, UserSecret and Xpath. Each is a sink *kind*, not a function. | The next statement, or the whole function in the docblock form. The docs do not define the scope of the line-level form precisely. |
| PHPStan | `// @phpstan-ignore <id>[, <id>] [(reason)]`; `// @phpstan-ignore-line`; `// @phpstan-ignore-next-line` | `@phpstan-ignore` requires an identifier. The `-line` and `-next-line` forms silence everything. | Alone on a line, `@phpstan-ignore` covers the next line, otherwise its own. `-line` covers its own line, `-next-line` the next. |
| PHPStan security | None of the identifiers on phpstan.org/error-identifiers concerns security. The third-party extension spaze/phpstan-disallowed-calls bundles dangerous, execution and insecure call lists (`eval()`, `extract()`, `phpinfo()`, `exec()`/`shell_exec()`, `md5()`, `sha1()` and others). Its identifiers are generic, for example `disallowed.function`, `disallowed.eval` and `disallowed.backtick`. | Category only, never the function, except `disallowed.eval` and `disallowed.backtick`. | As for PHPStan |
| Semgrep / Opengrep | `// nosemgrep` or `// nosemgrep: <ns.rule-id>[, …]` | Optional rule id, which must include its namespace. Without one, everything is silenced. | The first line of the match or the line before it. Semgrep keeps the finding with the triage state "Ignored". |
| SonarQube | `//NOSONAR` | **No.** It suppresses "all issues – now and in the future" on the line. | Its own line |
| Progpilot (latest v1.3.0, 2025-08-17) | **No inline marker.** False positives go in a JSON file (`{"false_positives":[{"vuln_id":"<sha256>"}]}`) or through `setFalsePositives()`. | n/a (hash-keyed) | n/a |

## 3. Which markers name PHP built-ins

The checks below fire on PHP built-ins. Each WPCS code is built as `group_name + "_" + matched function`, passed through `stringToErrorcode`, which turns any non-alphanumeric character into `_`.

- **`WordPress.WP.AlternativeFunctions.<group>_<fn>`** (in WordPress-Extra). The groups and their built-ins:
  - `curl_*` (except `curl_version`), so for example `curl_curl_init`;
  - `parse_url`, `json_encode`, `file_get_contents` and `unlink`, so for example `file_get_contents_file_get_contents`;
  - `rename`;
  - `file_system_operations_*`: chgrp, chmod, chown, fclose, file_put_contents, fopen, fputs, fread, fsockopen, fwrite, is_writable, is_writeable, mkdir, pfsockopen, readfile, rmdir, touch. The prefix was `file_system_read_*` before WPCS 3.0.0.
  - `strip_tags`, `rand_seeding_{mt_srand,srand}` and `rand_{mt_rand,rand}`.

  `file_get_contents` is not reported for local paths, and it gets a URL message when the argument contains `http:` or `https:`.
- **`WordPress.PHP.DiscouragedPHPFunctions.<group>_<fn>`** (Extra, all warnings). The groups:
  - `serialize_{serialize,unserialize}` and `urlencode`;
  - `runtime_configuration_*`: error_reporting, ini_restore, apache_setenv, putenv, set_include_path, restore_include_path, magic_quotes_runtime, set_magic_quotes_runtime, dl;
  - `system_calls_*`: exec, passthru, proc_open, shell_exec, system, popen;
  - `obfuscation_*`: base64_decode/encode, convert_uudecode/uuencode, str_rot13.
- **`WordPress.DB.RestrictedFunctions.mysql_<fn>`** (Core) fires on `mysql_*`, `mysqli_*`, `mysqlnd_*` and `maxdb_*`. **`WordPress.DB.RestrictedClasses.mysql_…`** (Core) fires on the classes `mysqli`, `PDO` and `PDOStatement`.
- **`WordPress.PHP.RestrictedPHPFunctions`** (Core) fires on `create_function`.
- **`Squiz.PHP.Eval.Discouraged`** (Core, raised to an error) fires on `eval`. **`Generic.PHP.BacktickOperator`** (Core) fires on the backtick operator. Both are language constructs, not stub functions.
- **`WordPress.Security.ValidatedSanitizedInput.{InputNotValidated,InputNotSanitized,InputNotValidatedNotSanitized,MissingUnslash}`** fire on superglobal reads, excluding `$GLOBALS`. The unslash check applies to `$_COOKIE`, `$_GET`, `$_POST`, `$_REQUEST` and `$_SERVER`.
- **`WordPress.Security.NonceVerification.{Missing,Recommended}`** fire on `$_POST` and `$_FILES` (Missing) and on `$_GET` and `$_REQUEST` (Recommended). These are PHP sources, but the check itself is WordPress-specific: a nonce check.
- **`WordPress.Security.EscapeOutput.{OutputNotEscaped,ExceptionNotEscaped,HeredocOutputNotEscaped,UnsafePrintingFunction,UnsafeSearchQuery}`** fire on `echo`, `<?=`, `print`, `exit`/`die` and `throw`, which are constructs. They also fire on the built-ins `printf`, `vprintf`, `trigger_error` and `user_error`. The rest of its printing list is WordPress functions (`_e`, `_ex`, `wp_die`, `_deprecated_*`, …).

These do **not** name PHP built-ins:
- `WordPress.DB.PreparedSQL.{InterpolatedNotPrepared,NotPrepared}` covers only `$wpdb->get_var/get_col/get_row/get_results/prepare/query`.
- `WordPress.Security.SafeRedirect` covers `wp_redirect`.
- `PluginMenuSlug` is a WordPress API check.

phpcs-security-audit's sniffs do fire on built-ins, but by family:
- `BadFunctions.SystemExecFunctions` covers exec, passthru, proc_open, popen, shell_exec, system, pcntl_exec.
- `FilesystemFunctions` is a long list that ends with curl_exec and curl_multi_exec.
- `CryptoFunctions` covers md5, sha1, base64_*, mcrypt, openssl and more.
- `CallbackFunctions` and `FunctionHandlingFunctions` cover call_user_func and similar.
- Its user-input regex matches `$_GET`, `$_POST`, `$_REQUEST`, `$_COOKIE`, `$_SERVER`, `$_FILES` and `$_ENV`, plus `getenv` and `apache_getenv`.
- Other sniffs: NoEvals, Backticks, PregReplace, Phpinfos, Asserts, EasyRFI, EasyXSS, Mysqli and Misc.*.

Semgrep's `php.lang.security.*` rule ids also name built-ins, for example exec-use, eval-use, unserialize-use, curl-ssl-verifypeer-off, backticks-use, unlink-use, assert-use, phpinfo-use, mcrypt-use, ftp-use, php-ssrf and tainted-exec.

## 4. phpcs-security-audit

It is not maintained in practice:
- Its only release is **2.0.1 (2019-08-05)**.
- The last commit on master is 8bb3a19 (2020-03-16), and `pushed_at` is 2023-01-05.
- It is not archived, and has 27 open issues.
- The README says the v3 Composer package is unreleased.

## Recommendation for C8

1. **Primary floor marker:** `phpcs:ignore` or `phpcs:disable` comments that name a code or sniff on a reviewed key list. The list would be a file like `fsb-security-keys.txt`, mapping each code to the built-ins it fires on, taken from the sources above:
   - `WordPress.WP.AlternativeFunctions.*`
   - `WordPress.PHP.DiscouragedPHPFunctions.*`
   - `WordPress.DB.RestrictedFunctions.*`, `WordPress.DB.RestrictedClasses.*`
   - `WordPress.PHP.RestrictedPHPFunctions.*`
   - `WordPress.Security.ValidatedSanitizedInput.*`, `NonceVerification.*`, `EscapeOutput.*` (for the built-in or superglobal lines)
   - `Squiz.PHP.Eval.Discouraged`, `Generic.PHP.BacktickOperator.*`
   - `Security.BadFunctions.*` and the other phpcs-security-audit codes, if any corpus uses them.

   The floor tool must:
   - give the own-line versus next-line placement rule for `phpcs:ignore`;
   - cover `phpcs:disable` blocks;
   - accept sniff-level names, which name a family, not a function;
   - drop codes whose built-ins the map excludes, such as fclose or is_writable;
   - reject a bare `phpcs:ignore` the way it rejects blanket markers.

   A code like `file_get_contents_file_get_contents` ties to one function. A sniff-level name or a phpcs-security-audit family ties to a fixed set.
2. **Secondary, optional:** `@psalm-suppress Tainted<Kind>` (the sink kind, not the function), and `nosemgrep: php.lang.security.<rule>` (named rule ids only).
3. **Exclude:** `//NOSONAR` (blanket), `@phpstan-ignore-line` and `@phpstan-ignore-next-line` (blanket), `disallowed.function` (no function named), and Progpilot (no inline marker).

Judgement call for the main agent: AlternativeFunctions and DiscouragedPHPFunctions are WordPress hygiene sniffs as well as security ones. Suppressing one shows that a built-in call is on the line, not that it got a security review. That is enough for the floor's purpose ("a place the map must have a point"), but it is weaker than gosec or find-sec-bugs. The floor will also only be non-zero on corpora that use WPCS, which are WordPress plugins or themes. A corpus with no WPCS will read 0/0, as JavaScript's did.

Findings:
1. `phpcs:ignore` takes code lists and covers its own line plus the next when it stands alone; the `@codingStandards*` forms were removed in 4.0. Source: PHPCS wiki Advanced-Usage, current, with PHPCS 4.0.4 / 3.13.6 from 2026-08-06; documented. This is the marker's syntax and scope.
2. WPCS codes are built as `stringToErrorcode($group_name . '_' . $matched_content)`, and the group lists name built-ins. Source: WPCS develop branch, `AbstractFunctionRestrictionsSniff.php`, `WP/AlternativeFunctionsSniff.php`, `PHP/DiscouragedPHPFunctionsSniff.php` and `DB/Restricted*Sniff.php`, at 3.4.1 (2026-07-27); observed in the source. This ties a code to a function.
3. `WordPress.DB.PreparedSQL` targets `$wpdb` only. Source: WPCS develop, `DB/PreparedSQLSniff.php`; observed. That code is excluded from the key list.
4. phpcs-security-audit's last release is 2.0.1 (2019) and its last commit was in 2020. Source: GitHub API (releases, commits, repo); observed. The tool is deprioritised.
5. NOSONAR suppresses all issues on the line, and Progpilot suppresses by hash only. Sources: SonarQube 10.6 "Managing issues" and Progpilot `docs/FALSE_POSITIVES.md` (v1.3.0); documented. Both are excluded.

Conflicts: The SonarSource language pages disagree on whether NOSONAR is case-sensitive. It does not matter here, since NOSONAR is excluded either way.

Settling check: none. Optionally, to confirm that Opengrep 1.30.0 also accepts `noopengrep`, search the pinned `../opengrep` source for the ignore-annotation regex. This only matters if `nosemgrep` is adopted.

Omitted: 3. Exakat, RIPS and the old WPCS whitelist strings were not researched; for the last, only the deprecation in 2.0.0-RC1 and the removal in 3.0.0 are cited.

Limitations:
- `noopengrep` rests on a secondary source only.
- Psalm's docs do not define the exact scope of the line-level form.
- No probe was run on a real corpus, so how often each WPCS code appears in practice is not measured.

## URLs relied on
- https://github.com/PHPCSStandards/PHP_CodeSniffer/wiki/Advanced-Usage
- https://api.github.com/repos/PHPCSStandards/PHP_CodeSniffer/releases?per_page=5
- https://api.github.com/repos/WordPress/WordPress-Coding-Standards/releases?per_page=5
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/CHANGELOG.md
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress/AbstractFunctionRestrictionsSniff.php
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress/Sniffs/WP/AlternativeFunctionsSniff.php
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress/Sniffs/PHP/DiscouragedPHPFunctionsSniff.php
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress/Sniffs/DB/RestrictedFunctionsSniff.php
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress/Sniffs/DB/RestrictedClassesSniff.php
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress/Sniffs/DB/PreparedSQLSniff.php
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress/Sniffs/Security/ValidatedSanitizedInputSniff.php
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress/Sniffs/Security/NonceVerificationSniff.php
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress/Sniffs/Security/EscapeOutputSniff.php
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress/Helpers/PrintingFunctionsTrait.php
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress-Core/ruleset.xml
- https://raw.githubusercontent.com/WordPress/WordPress-Coding-Standards/develop/WordPress-Extra/ruleset.xml
- https://raw.githubusercontent.com/PHPCSStandards/PHPCSUtils/develop/PHPCSUtils/Utils/MessageHelper.php
- https://github.com/FloeDesignTechnologies/phpcs-security-audit
- https://api.github.com/repos/FloeDesignTechnologies/phpcs-security-audit
- https://api.github.com/repos/FloeDesignTechnologies/phpcs-security-audit/releases
- https://api.github.com/repos/FloeDesignTechnologies/phpcs-security-audit/commits?per_page=5
- https://api.github.com/repos/FloeDesignTechnologies/phpcs-security-audit/git/trees/master?recursive=1
- https://raw.githubusercontent.com/FloeDesignTechnologies/phpcs-security-audit/master/Security/ruleset.xml
- https://raw.githubusercontent.com/FloeDesignTechnologies/phpcs-security-audit/master/Security/Sniffs/BadFunctions/SystemExecFunctionsSniff.php
- https://raw.githubusercontent.com/FloeDesignTechnologies/phpcs-security-audit/master/Security/Sniffs/Utils.php
- https://psalm.dev/docs/security_analysis/
- https://psalm.dev/docs/running_psalm/issues/
- https://psalm.dev/docs/running_psalm/dealing_with_code_issues/
- https://api.github.com/repos/vimeo/psalm/releases?per_page=5
- https://phpstan.org/user-guide/ignoring-errors
- https://phpstan.org/error-identifiers
- https://github.com/spaze/phpstan-disallowed-calls
- https://raw.githubusercontent.com/spaze/phpstan-disallowed-calls/main/docs/configuration-bundled.md
- https://raw.githubusercontent.com/spaze/phpstan-disallowed-calls/main/disallowed-dangerous-calls.neon
- https://raw.githubusercontent.com/spaze/phpstan-disallowed-calls/main/src/RuleErrors/ErrorIdentifiers.php
- https://docs.semgrep.dev/ignoring-files-folders-code
- https://api.github.com/repos/semgrep/semgrep-rules/contents/php/lang/security
- https://docs.sonarsource.com/sonarqube-server/10.6/user-guide/issues/managing
- https://github.com/designsecurity/progpilot
- https://raw.githubusercontent.com/designsecurity/progpilot/master/docs/FALSE_POSITIVES.md
- https://raw.githubusercontent.com/designsecurity/progpilot/master/docs/API.md
- https://api.github.com/repos/designsecurity/progpilot/releases?per_page=3
