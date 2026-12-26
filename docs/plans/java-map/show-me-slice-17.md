## Delivered

Slice 17 classifies desktop and UI. Every one of the 18,983 ids in its 53 packages is mapped or excluded with a reason: 159 mapped, 18,824 excluded, unreviewed 0. No code changed: `build/lang/java.py`, the two test modules, `tools` and `Makefile` are unchanged, and so is `FIXTURE_BUDGET` (20,000,000). Diff from e72423b to 229313c:

```text
maps/java.yaml                      159 entries (221 labels), 172 exclusions (99 exact, 73 globs); 60 via: [typed]
rules/java/poi-{entrypoint,sanitizer,sink,source}.yaml   regenerated; config, crypto, guard, propagator byte-identical
                                    1951 rules in 8 role files (1,730 + 221)
tests/java/generated/poi-*/0N.java  regenerated; new poi-sink/08.java, 09.java, 10.java (C78 split); 22 fixture files
coverage/java-coverage.json         50240 symbols, mapped 1695, excluded 47240, unreviewed 1305 (all slice 18); packages 273/277
docs/plans/java-map/04-slices.md    row C94 only: your confirmation of slice 16's calls
```

By label: sink 179 (code-eval 58, deserialize 49, net-outbound 35, file-read 14, file-write 14, process-exec 6, reflection 3); source 37 (ipc 30, file-read 2, env 2, cli-arg 2, network 1); entrypoint 3 (event 3); sanitizer 2 (allowlist 2). Go and Python generated files did not move (T26).

**The checks that failed first.** Label review probes on the pinned JDK (a local HTTP server and an `Evil` class), then the same lines after the fix:

```diff
- HTMLEditorKit.read / HTMLDocument.setInnerHTML: GET /link.css, /imp.css, /inner.css   (builders: deserialize only)
+ eight HTML document builders + InsertHTMLTextAction.insertHTML: sink/net-outbound      (R.java:58-:61, R3.java:23)
- StyleSheet.addRule / loadRules: GET /addrule.css, /load.css                           (excluded)
+ mapped sink/net-outbound, typed-only                                                   (R3.java:15-:16)
- getFlavorsForNative("JAVA_DATAFLAVOR:...; class=Evil"): EVIL <clinit> ran             (excluded)
+ getFlavorsForNative(s) mapped sink/code-eval; round 2: 9 clipboard/drop entries + code-eval on getData, getTransferData (R4.java:12-:24)
```

## Proof

```text
promise              -> witness (N=17, final map ba92a5d9)  -> observed
coverage             -> (1) coverage.py per package         -> unreviewed 0; mapped + excluded 18983
CI contract          -> (2) make generate && make check     -> exit=0; passed=92 failed=0; timed out 0; Ran 327 tests OK (skipped=113)
recall/precision C75 -> (3) make regress-java               -> remoting 729/741 (0.9838), Stapler 234/240 (0.9750); precision 100.0% both
regress time C75     -> (3) /usr/bin/time                   -> real 1092.99 s (bound 1,200 s: 91%)
Go/Python (C59)      -> (4) regress diff                    -> both exit=0; 36 TOTAL; empty diff
source-sink          -> (5) - read: lines                   -> 11 functions (remoting 10, Stapler 1), 11 read lines
rule-test cost C92   -> ten changed sink files, alone       -> all pass; slowest poi-sink/07.java 123.94 s (62% of 200 s)
```

**Recall is unchanged, and it says nothing about this slice.** Neither corpus uses any slice-17 package (grep over `corpus/remoting` and `corpus/stapler` prints nothing), so every slice-17 row reads 0 sites and 0 points. Every slice-17 label is checked only by the generated fixtures, the probes (`Q.java`, `R.java`-`R4.java`, `P1.java`-`P4.java`, `shadow/U.java`) and the label review. The 11 source-sink functions are slice 16's, with the same rows, and each was read again.

**Regress wall time is a watch item.** It was 1,092.99 s on the final map, against 883.13 s on the implementer's run. That is 91% of C75's 1,200 s bound, so the watch continues into slice 18.

**Reviews.** Label review: **FIX, FIX, SHIP**.
- Round 1 had three findings, each reproduced with a probe. The eight HTML document builders fetch `<link>` and `@import` stylesheets, so they now carry net-outbound. `StyleSheet.addRule`/`loadRules` fetch through an internal `importStyleSheet`, so they are now mapped. `SystemFlavorMap.getFlavorsForNative(s)` initializes a class named in a clipboard format, so it is now mapped code-eval. The reviewer judged call 12 consistent with slice 16: `JSSecurityManager.getProviders` iterates `ServiceLoader` on every call with no cache, like `Chronology.getAvailableChronologies`.
- Round 2: the clipboard and drag-and-drop flavor reads had been left unlabelled as cache-dependent. The cache key is the format name another application chooses, so the load is caller-steered. They are now mapped (call 29).
- Round 3: SHIP. The reviewer re-derived 159 entries, 221 labels, 60 typed-only and 172 exclusions.

**qa=VERIFIED** on the second run, after text fixes where an earlier map was called "final".

## Limits

- **Limits 1, open: name-only chain matches.** Chain-kept entries match non-JDK producers with the same name (`P1.java:49`-`:66`). The `Transferable` interface entry reaches slice 12's `javax.activation.DataHandler` (`getDataHandler().getTransferData(f)` gets source/ipc, deserialize and code-eval). Wrong ids under single-type imports (`P3.java:16`-`:19`) and same-package classes (`shadow/U.java:9`-`:10`) are still open.
- **Limits 14-15, open: state-dependent paths recorded, not mapped.**
  - `UIDefaults.get`/`UIManager.get` running a `ProxyLazyValue`.
  - `JTextComponent.read` with the HTML kit.
  - `ParserDelegator.parse` with an `HTMLDocument.HTMLReader`.
  - An `HTMLDocument` shown with `setDocument`, which builds its views.
  - `FileSystemView.isParent`.
  - `BasicLookAndFeel`'s sounds.
  - `Transferable.getTransferDataFlavors`/`isDataFlavorSupported` and `TransferSupport`'s flavor queries, which depend on the receiver.
- **Limits 12.** The release-specific claims (applet, jdk8u `Toolkit`, `PrinterJob`, `Translator`, `JDK13Services`) rest on sources fetched from GitHub. Only the pinned JDK 27 is installed, so none of them was run.
- **Limits 11.** Recall does not measure this slice (above).
- **Limits 2-10.** These cover typed-only misses, HTML in plain labels (call 13), collapsed overloads, Java Sound, printing, Robot, device-state paths and the file chooser listing.
- Judgement calls 1-29 are unconfirmed (C72).

## Judgement calls (C72: confirm or correct each before slice 18)

Decided by rule or precedent, listed for completeness:

- **1** Typed text and dialog results are source/ipc: `JTextComponent.getText`, `Document.getText`, `JPasswordField.getPassword`, `JFileChooser.getSelectedFile(s)`, `JOptionPane.showInputDialog`, AWT `TextComponent`, `FileDialog`. Confirmations, colours and bounded values are excluded.
- **4** `Desktop.browse`/`mail`/`open`/`edit`/`print`/`browseFileDirectory` are sink/process-exec, and `moveToTrash` is sink/file-write.
- **11** `ImageIO.read` and the `ImageReader` decodes are sink/deserialize. `getWidth`/`getHeight` are sanitizer/allowlist.
- **17** `JComboBox.getSelectedItem` and `ComboBoxEditor.getItem` are source/ipc, typed-only.
- **19** The HTML parsers are sink/deserialize. The builders and `StyleSheet.importStyleSheet`/`addRule`/`loadRules` are also sink/net-outbound.
- **21-23** Listeners, events and adapters, the components and drawing, and the removed APIs are excluded or judged across their releases.
- **25** The `FileImage*`/`FileCacheImage*` stream classes get file-read or file-write.
- **27** `PrinterJob.getPrinterJob` is excluded, as slice-12 call 3.

Open (choice -> alternative). **Bold** = a stated departure or a flag:

- **1 (part)** `JFormattedTextField.getValue` is source/ipc. -> exclude it as a converted value.
- **2** The applet fetches are net-outbound + deserialize, `newAudioClip` adds code-eval, and `showDocument` is net-outbound. -> exclude the applet API, or `showDocument` process-exec.
- **3** `Applet`/`AppletStub.getParameter` are source/cli-arg. -> source/http-request, or exclude.
- **5 (departure)** The `Desktop` handler registrations (`setOpenURIHandler`, `setOpenFileHandler`, `setPrintFileHandler`) are entrypoint/event, unlike the listener exclusions, and the event getters are source/ipc. -> exclude all six as listeners.
- **6 (departure from `tkinter.PhotoImage`)** `Toolkit.getImage`/`createImage` and the `ImageIcon` class are file-read, net-outbound and deserialize. -> exclude `ImageIcon`.
- **7** `Font.createFont` and `ICC_Profile.getInstance` are file-read + deserialize, and `Font.getFont`/`Color.getColor` are source/env. -> exclude the two property readers.
- **8 (flagged)** Printing is excluded although on Unix it runs `/usr/bin/lpr`. Only a print-to-file `Destination`/`JobAttributes` is file-write. -> process-exec on `DocPrintJob.print`/`PrinterJob.print`/`PrintJob`, or net-outbound for a URL document.
- **9 (flagged)** Clipboard reads (`Clipboard.getData`, `Transferable.getTransferData`) also get sink/deserialize, so every `stringFlavor` paste does. -> source/ipc only.
- **10 (flagged)** Every `new DataFlavor(...)` is code-eval, `DataFlavor(Class, String)` included. So are `tryToLoadClass`, `decodeDataFlavor` and `getFlavorsForNative(s)`. -> map only `tryToLoadClass` and `decodeDataFlavor`.
- **11 (part)** The `ImageReader` metadata reads are sink/deserialize. -> exclude them.
- **12 (departure; flagged)** All 29 `AudioSystem`/`MidiSystem` lookups are code-eval although unsteered: they run `ServiceLoader` on every call with no cache. The cost is that any function that reads input and plays a sound becomes source ∩ sink. -> label only the loaders and writers, and exclude the device lookups.
- **13 (flagged)** The `JEditorPane` labels (net-outbound, deserialize, code-eval) apply even to `new JEditorPane()`. HTML in plain labels is NOT labelled, yet a probe shows `new JLabel().setText("<html>…@import…")` fetches synchronously on every call. -> net-outbound, typed-only, on the HTML-rendering components' text setters (`JLabel.setText`, `AbstractButton.setText`, `JComponent.setToolTipText`, `JToolTip.setTipText`) with `BasicHTML.createHTMLView`/`updateRenderer`.
- **14 (departure)** The class-name registries are excluded (`registerEditorKitForContentType`, `installLookAndFeel`, `UIDefaults.getUIClass`, ...). `setLookAndFeel`, `ProxyLazyValue`, `TransferHandler` and `SynthLookAndFeel.load` are mapped. -> code-eval on the registrations or the selectors.
- **15** `HyperlinkEvent.getURL`/`getDescription` and `FormSubmitEvent.getData` are source/ipc. -> exclude them as event fields, or source/network.
- **16 (flagged)** `Robot`, screen capture and the Java Sound devices are excluded. -> source/ipc on `createScreenCapture`/`TargetDataLine.read`, and sink/process-exec on `Robot`'s key and mouse methods (input injection into any window).
- **18 (departure from `tkinter.tix.DirList.chdir`)** The `JFileChooser` directory listing is not labelled. `FileSystemView.getFiles` is file-read, and `createNewFolder`/`renameFile` are file-write. -> file-read on the `JFileChooser` class and `setCurrentDirectory`.
- **19 (part)** `RTFEditorKit.read` is sink/deserialize. -> exclude it.
- **20** `getAudioFileFormat`/`getMidiFileFormat` are net-outbound for their URL overload. -> exclude both as probes.
- **24** The typed-only line: 60 typed-only, 99 not. -> typed-only for every instance entry.
- **26** `getSystemClipboard`, `getDesktopProperty` and the others are excluded. -> source/env on `getDesktopProperty`.
- **28 (flagged)** Edited table and tree cells are excluded (`JTable.getValueAt`, the `getCellEditorValue`s). -> source/ipc, typed-only, on `CellEditor`/`DefaultCellEditor.getCellEditorValue`.
- **29 (flagged)** Every clipboard read and drop-event flavor query is code-eval, including on a program-owned clipboard where nothing is translated. -> record them and do not label them, or label only `getData` and `getTransferData`.

## Next

Slice 18 classifies incubator and the rest (1,305 ids). It starts after you confirm or correct calls 1-29 (C72). Then come slice 19 (the cross-check against the bundled rules) and slice 20 (complete and documented).

## Recommendation

Continue to slice 18 once you have answered the departures (calls 5, 6, 12, 14 and 18) and the flagged calls (8, 9, 10, 12, 13, 16, 28 and 29). Three of them carry a stated cost. Call 13 leaves a measured synchronous fetch unlabelled. Calls 12 and 29 make any sound or paste handler a source ∩ sink function.

Slice 17 complete: completion commit 229313c, proof-line commit a2400d7 (both pushed). The commit also carries row C94, your confirmation of slice 16's calls. No code changed. `FIXTURE_BUDGET` is unchanged, and the slowest rule-test file on the final bytes takes 123.94 s.
Sources: evidence/slice-17.md (Files, Counts, Witness results, per-file times, Recall, effectful-primitive search, one-level search, typed-only line and probe, Judgement calls 1-29, source-sink hits read, Label review rounds 1-3, Deviations 5-6, tdd, Limits 1-15, Direct witness, Reviews); 04-slices.md slice 17-20 rows, C75, C94; 00-status.md proof line.
Confirm slice 17's judgement calls as listed, or say which to change?
