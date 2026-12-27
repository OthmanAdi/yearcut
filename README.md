<p align="center">
  <picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/yearcut.png"><img src="assets/banner.gif" alt="Yearcut. Pink and black snapshots race into a six-print strip beside a photographer." width="100%"></picture>
</p>

# Yearcut · Make a year recap with a coding agent

**Yearcut turns a folder of photos and moments from videos into a moving contact sheet.** Ask Codex or Claude Code for a year wrap, a travel diary or a project recap. You get a vertical MP4, a still poster and an editable cut. The renderer runs locally with Python, Pillow and FFmpeg. It needs no model API key or cloud video service.

> Make my 2026 recap from the album I attached. Give each pair of months a window. Keep the train in spring and end on the fireworks. Save the cut beside the album.

[Install](#install-yearcut) · [Make a recap](#make-a-recap) · [Edit the cut](docs/recipes.md) · [How the motion works](docs/style.md) · [Agent instructions](SKILL.md)

## A year in six pictures

Each burst of photos shrinks into place. The white date disappears. One picture stays behind. The next group starts over it until the page is full.

**Rapid cuts** · [View the still gallery](docs/stills.md) or choose `--pace gentle` for a slower export.

<p align="center">
  <picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/paper.png"><img src="assets/paper.gif" width="39%" alt="Animated vertical year wrap. 103 photos shrink in steps and leave six pictures on a cream page."></picture>
  &nbsp;&nbsp;
  <img src="assets/paper.png" width="39%" alt="The final six pictures. Coffee, a dog, a coast, a diving board, a cabin and fireworks.">
</p>

The gallery runs at 12 cuts a second during the bursts. The default portrait export keeps the [original 12.17-second rhythm](docs/style.md) with six populated groups. A single picture per group works too. Each one moves through the same steps.

## Install Yearcut

Python 3.10 or later, Pillow 10.1 or later, and FFmpeg with `libx264` and `ffprobe`. Still-image posters need only Python and Pillow. Check the code before installing any agent skill.

**Codex** · Clone into the personal skills directory. Run this from a shell that expands `~`, including PowerShell.

```sh
git clone https://github.com/OthmanAdi/yearcut.git ~/.agents/skills/yearcut
cd ~/.agents/skills/yearcut
```

**Claude Code** · Use the personal Claude skills directory instead.

```sh
git clone https://github.com/OthmanAdi/yearcut.git ~/.claude/skills/yearcut
cd ~/.claude/skills/yearcut
```

**Any terminal** · A regular checkout works without an agent. From the project root, activate your preferred Python environment and run the following.

```sh
python -m pip install -r requirements.txt
python scripts/yearcut.py doctor
```

Install FFmpeg separately if the check reports a missing encoder or probe. Start a fresh agent session if needed. Ask for `$yearcut` in Codex or `/yearcut` in Claude Code. The [skill file](SKILL.md) teaches the agent how to choose shots, resolve gaps, inspect the result and revise just one group.

## Make a recap

The [starter album](examples/album) has 30 original AI-generated pictures with fictional dates. For this page I added 90 more. Each gallery loop cuts through 103 different photos, then holds on the same final pictures as the starter album. You can use a much smaller collection.

```sh
python scripts/yearcut.py make --media examples/album --out ../my-year --title "the year i kept" --subtitle "one good thing"
```

Replace `examples/album` with the folder you want. Choose an unused destination outside it. To change the last picture in a group, move the desired item to the end of that group in `plan.json`. Then render a new version.

```sh
python scripts/yearcut.py render ../my-year/plan.json --media examples/album --out ../my-year-v2
```

| File | What you can do with it |
| --- | --- |
| `yearcut.mp4` | Watch the finished H.264 video. It is silent unless you specify your own authorized audio. |
| `poster.png` | Keep the last frame as a photo print or cover. |
| `plan.json` | Change dates, titles, photo order, focus points or video frame selections. Contains filenames. |
| `timing.json` | Inspect when each image appears and where it lands. Coordinates use the portrait design space. |
| `report.json` | See skipped files, missing months and the decoded export dimensions, duration and frame count. |

## Other ways to tell the year

<table>
<tr><th width="43%">Twelve months · square</th><th>Four quarters · landscape</th></tr>
<tr>
<td><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/rose.png"><img src="assets/rose.gif" alt="Animated monthly photo grid on rose paper. One image settles into each calendar month."></picture></td>
<td><picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/ink.png"><img src="assets/ink.gif" alt="Four seasons of the same album settle onto an ink background in a landscape frame."></picture></td>
</tr>
<tr>
<td><code>--layout months --shape square --theme rose</code> · <a href="assets/rose.png">Still</a></td>
<td><code>--layout seasons --shape landscape --theme ink</code> · <a href="assets/ink.png">Still</a></td>
</tr>
</table>

These flags choose the layout and colors. The GIFs use a faster editorial cut for this page. [See how the timing differs](docs/verification.md).

Try **“Use my six project folders as chapters, keep each before-and-after pair together and land on the result.”** The agent can organize up to twelve custom groups, rewrite the labels and keep real album dates out of a work retrospective. [Commands and editing examples](docs/recipes.md).

## Questions people ask

### Can I make a year wrap without dates?

Yes. Use `--mode chapters` for a sequence or add `--layout custom` for one chapter per top-level folder. Calendar mode reports missing data. It does not silently substitute filesystem modification times.

### Can it use iPhone photos and clips?

Use JPEG, PNG or static WebP images, or select frames from MOV, MP4, M4V, WebM or MKV files. Convert HEIC copies before importing. Yearcut uses still frames from video clips. It does not play or transcribe their audio.

### Can the agent edit just one photo?

Yes. Ask it to change the focus, order or closing picture of a single group. The JSON plan is the editable source. Re-rendering preserves the original media and the previous delivery.

### Are my files uploaded?

Yearcut's renderer reads local files. It has no upload step or remote API. Your chosen agent, workspace and cloud sync settings have their own data policies. Keep private plans and media outside public repositories.

### Can I make this without AI?

Yes. Run the same command directly. Python assembles the photos. FFmpeg encodes the result. The agent helps choose and revise the shots.

## Source and verification

The six-window motion was studied from [Ashley L’s year recap](https://www.instagram.com/p/Dgx_TGhBudo/). [Read the timings, variations and limits](docs/style.md). All visuals here were generated for this project. The original reel and music are excluded.

Run `python -B -m unittest discover -s tests` to check the local implementation. See [the operating notes](docs/verification.md) for what was measured and what remains untested.

[MIT](LICENSE) covers the code, documentation and original examples. Your own media keeps its existing rights. [Privacy notes](SECURITY.md) · [Release notes](CHANGELOG.md) · Created by [OthmanAdi](https://github.com/OthmanAdi).
