<p align="center">
  <img src="assets/yearcut.png" alt="Yearcut, a black and hot pink halftone masthead with a photographer and six miniature prints" width="100%">
</p>

# Yearcut · Make a year recap with a coding agent

**Yearcut turns a folder of photos and moments from videos into a moving contact sheet.** Ask Codex or Claude Code for a year wrap, a travel diary or a project recap. You get a vertical MP4, a still poster and an editable cut. The renderer runs locally with Python, Pillow and FFmpeg. It needs no model API key or cloud video service.

> Make my 2026 recap from the album I attached. Give each pair of months a window. Keep the train in spring and end on the fireworks. Save the cut beside the album.

[Install](#install-yearcut) · [Make a recap](#make-a-recap) · [Edit the cut](docs/recipes.md) · [How the motion works](docs/style.md) · [Agent instructions](SKILL.md)

## A year in six pictures

Each burst of photos shrinks into place. The white date disappears. One picture stays behind. The next group starts over it until the page is full.

**Motion note** · The first animation has rapid cuts. [Open a still instead](assets/paper.png) or use `--pace gentle`.

<p align="center">
  <img src="assets/paper.gif" width="39%" alt="Animated vertical year wrap. Thirty photos shrink in steps and leave six pictures on a cream page.">
  &nbsp;&nbsp;
  <img src="assets/paper.png" width="39%" alt="The final six pictures. Coffee, a dog, a coast, a diving board, a cabin and fireworks.">
</p>

The portrait preset uses 103 timed visual states over 12.17 seconds when all six groups have media. It can reuse a picture across several steps. A camera roll with six photographs works too.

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

The included [album](examples/album) contains 30 original AI-generated pictures with fictional dates. The three GIFs in this README are real exports made from those pictures.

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
<td><img src="assets/rose.gif" alt="Animated monthly photo grid on rose paper. One image settles into each calendar month."></td>
<td><img src="assets/ink.gif" alt="Four seasons of the same album settle onto an ink background in a landscape frame."></td>
</tr>
<tr>
<td><code>--layout months --shape square --theme rose --pace gentle</code> · <a href="assets/rose.png">Still</a></td>
<td><code>--layout seasons --shape landscape --theme ink --pace gentle</code> · <a href="assets/ink.png">Still</a></td>
</tr>
</table>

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
