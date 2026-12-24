"""Typer CLI entrypoint for Code2Audio."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TaskProgressColumn, TextColumn
from rich.table import Table

from code2audio import __version__
from code2audio.config import AppConfig, SignpostMode, load_config
from code2audio.models import BookManifest
from code2audio.stages.chunker import run_chunker
from code2audio.stages.narrator import run_narrator
from code2audio.stages.packager import package_m4b
from code2audio.stages.parser import parse_pdf
from code2audio.stages.synthesizer import run_synthesizer
from code2audio.utils.workspace import WorkspacePaths, load_manifest, save_manifest, slugify_book_name

app = typer.Typer(
    name="code2audio",
    help="Convert technical software engineering PDFs into chaptered .m4b audiobooks via Gemini API & Kokoro-82M.",
    no_args_is_help=True,
)
console = Console()


def _format_duration(ms: int) -> str:
    seconds = max(0, ms // 1000)
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}h {minutes:02d}m {secs:02d}s"
    return f"{minutes}m {secs:02d}s"


def _resolve_workspace(workspace_dir: Path) -> WorkspacePaths:
    return WorkspacePaths(root=Path(workspace_dir).resolve())


def _workspace_for_pdf(pdf_path: Path, cfg: AppConfig, workspace_override: Optional[Path]) -> WorkspacePaths:
    if workspace_override is not None:
        return WorkspacePaths(root=workspace_override.resolve())
    slug = slugify_book_name(pdf_path.name)
    return WorkspacePaths(root=(Path(cfg.workspace_root) / slug).resolve())


@app.callback(invoke_without_command=True)
def main_callback(
    version: bool = typer.Option(False, "--version", "-V", help="Show version and exit."),
) -> None:
    if version:
        console.print(f"code2audio {__version__}")
        raise typer.Exit()


@app.command("parse")
def cmd_parse(
    pdf: Path = typer.Argument(..., exists=True, readable=True, help="Path to the input PDF."),
    workspace: Optional[Path] = typer.Option(None, "--workspace", "-w", help="Output workspace directory."),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    extract_figures: Optional[bool] = typer.Option(None, "--extract-figures/--no-extract-figures", help="Extract diagram images for Gemini vision narration."),
    ocr: Optional[bool] = typer.Option(None, "--ocr/--no-ocr", help="Enable or disable Docling OCR."),
    force: bool = typer.Option(False, "--force", help="Re-parse even if 01_parsed.md already exists."),
) -> None:
    """Stage 1: Parse a PDF into layout-aware Markdown using Docling."""
    cfg = load_config(config)
    if extract_figures is not None:
        cfg.parser.extract_figures = extract_figures
    if ocr is not None:
        cfg.parser.do_ocr = ocr

    ws = _workspace_for_pdf(pdf, cfg, workspace)
    with console.status(f"[bold cyan]Parsing {pdf.name} with Docling...[/bold cyan]"):
        out = parse_pdf(pdf, ws, cfg.parser, force=force)
    console.print(f"[green]Parsed Markdown ready:[/green] {out}")


@app.command("chunk")
def cmd_chunk(
    workspace: Path = typer.Argument(..., exists=True, file_okay=False, help="Book workspace directory."),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    chapter_level: Optional[int] = typer.Option(None, "--chapter-level", min=1, max=6, help="Heading level that starts a chapter."),
    title: Optional[str] = typer.Option(None, "--title", help="Override book title."),
    author: Optional[str] = typer.Option(None, "--author", help="Override book author."),
) -> None:
    """Stage 2: Parse Markdown AST into typed chunks with surrounding context."""
    cfg = load_config(config)
    if chapter_level is not None:
        cfg.chunker.chapter_heading_level = chapter_level

    ws = _resolve_workspace(workspace)
    manifest = run_chunker(
        ws,
        cfg.chunker,
        title=title,
        author=author or cfg.packager.author,
    )
    counts = manifest.counts_by_kind()
    summary = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
    console.print(
        f"[green]Created {len(manifest.chunks)} chunks[/green] across "
        f"{len(manifest.chapter_indices())} chapter(s) ({summary}) -> {ws.chunks_json}"
    )


@app.command("narrate")
def cmd_narrate(
    workspace: Path = typer.Argument(..., exists=True, file_okay=False, help="Book workspace directory."),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Gemini model name (e.g. gemini-2.5-flash)."),
    vision_model: Optional[str] = typer.Option(None, "--vision-model", help="Optional separate Gemini vision model for figures."),
    force_code: bool = typer.Option(False, "--force-code", help="Regenerate Gemini narrations even when cached."),
) -> None:
    """Stage 3: Narrate code blocks, tables, and figures via the Gemini API."""
    cfg = load_config(config)
    if model:
        cfg.narrator.model = model
    if vision_model:
        cfg.narrator.vision_model = vision_model

    ws = _resolve_workspace(workspace)
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task_id = progress.add_task(f"Narrating with {cfg.narrator.model}...", total=None)

        def _cb(done: int, total: int, label: str) -> None:
            progress.update(task_id, total=total, completed=done, description=f"Narrating {label}")

        _, stats = run_narrator(ws, cfg.narrator, force_code=force_code, on_progress=_cb)

    console.print(
        f"[green]Narration complete:[/green] model={stats.model_used}, generated={stats.llm_generated}, "
        f"cached={stats.llm_cached}, prose={stats.prose_passthrough} -> {ws.script_json}"
    )


@app.command("synth")
def cmd_synth(
    workspace: Path = typer.Argument(..., exists=True, file_okay=False, help="Book workspace directory."),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    voice: Optional[str] = typer.Option(None, "--voice", help="Primary Kokoro voice (e.g. af_heart)."),
    code_voice: Optional[str] = typer.Option(None, "--code-voice", help="Secondary voice for code/table/figure narration."),
    signpost: Optional[SignpostMode] = typer.Option(None, "--signpost", help="Signpost mode: voice, chimes, both, none."),
    speed: Optional[float] = typer.Option(None, "--speed", help="Speech speed multiplier."),
    batch_prose_chars: Optional[int] = typer.Option(None, "--batch-prose-chars", help="Batch short prose chunks up to N chars (0=off)."),
    force: bool = typer.Option(False, "--force", help="Re-synthesize all WAV segments."),
) -> None:
    """Stage 4: Synthesize spoken script into WAV segments using Kokoro-82M."""
    cfg = load_config(config)
    if voice:
        cfg.synthesizer.voice = voice
    if code_voice:
        cfg.synthesizer.code_voice = code_voice
    if signpost:
        cfg.synthesizer.signpost_mode = signpost
    if speed is not None:
        cfg.synthesizer.speed = speed
    if batch_prose_chars is not None:
        cfg.synthesizer.batch_prose_chars = batch_prose_chars

    ws = _resolve_workspace(workspace)
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task_id = progress.add_task("Synthesizing audio with Kokoro...", total=None)

        def _cb(done: int, total: int, label: str) -> None:
            progress.update(task_id, total=total, completed=done, description=f"Synthesizing {label}")

        _, stats = run_synthesizer(ws, cfg.synthesizer, force=force, on_progress=_cb)

    console.print(
        f"[green]Synthesis complete:[/green] synthesized={stats.synthesized}, "
        f"cached={stats.skipped_cached}, audio={_format_duration(stats.total_duration_ms)} -> {ws.audio_dir}"
    )


@app.command("build")
def cmd_build(
    workspace: Path = typer.Argument(..., exists=True, file_okay=False, help="Book workspace directory."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output .m4b file path."),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    bitrate: Optional[str] = typer.Option(None, "--bitrate", help="AAC bitrate (e.g. 64k, 96k)."),
    title: Optional[str] = typer.Option(None, "--title", help="Audiobook title metadata."),
    author: Optional[str] = typer.Option(None, "--author", help="Audiobook author metadata."),
) -> None:
    """Stage 5: Stitch WAV segments and package chaptered .m4b audiobook."""
    cfg = load_config(config)
    if bitrate:
        cfg.packager.bitrate = bitrate

    ws = _resolve_workspace(workspace)
    with console.status("[bold cyan]Encoding chaptered .m4b with FFmpeg...[/bold cyan]"):
        result = package_m4b(ws, cfg.packager, output_path=output, title=title, author=author)

    console.print(
        f"[bold green]Audiobook built:[/bold green] {result.output_path} "
        f"({result.chapter_count} chapter(s), {_format_duration(result.total_duration_ms)})"
    )


@app.command("run")
def cmd_run(
    pdf: Path = typer.Argument(..., exists=True, readable=True, help="Path to the input PDF."),
    workspace: Optional[Path] = typer.Option(None, "--workspace", "-w", help="Workspace directory."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Final .m4b output path."),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Gemini model name (e.g. gemini-2.5-flash)."),
    vision_model: Optional[str] = typer.Option(None, "--vision-model", help="Optional vision model override for figures."),
    voice: Optional[str] = typer.Option(None, "--voice", help="Primary Kokoro voice."),
    code_voice: Optional[str] = typer.Option(None, "--code-voice", help="Secondary Kokoro voice for code blocks."),
    signpost: Optional[SignpostMode] = typer.Option(None, "--signpost", help="Signpost mode: voice, chimes, both, none."),
    bitrate: Optional[str] = typer.Option(None, "--bitrate", help="AAC bitrate (e.g. 64k, 96k)."),
    title: Optional[str] = typer.Option(None, "--title", help="Audiobook title."),
    author: Optional[str] = typer.Option(None, "--author", help="Audiobook author."),
    extract_figures: bool = typer.Option(False, "--extract-figures", help="Extract figures for Gemini vision narration."),
    force_code: bool = typer.Option(False, "--force-code", help="Regenerate cached Gemini narrations."),
) -> None:
    """Run the full 5-stage PDF-to-.m4b pipeline end-to-end."""
    cfg = load_config(config)
    if model:
        cfg.narrator.model = model
    if vision_model:
        cfg.narrator.vision_model = vision_model
    if voice:
        cfg.synthesizer.voice = voice
    if code_voice:
        cfg.synthesizer.code_voice = code_voice
    if signpost:
        cfg.synthesizer.signpost_mode = signpost
    if bitrate:
        cfg.packager.bitrate = bitrate
    if extract_figures:
        cfg.parser.extract_figures = True

    ws = _workspace_for_pdf(pdf, cfg, workspace)
    console.rule(f"[bold]Code2Audio Pipeline: {pdf.name}[/bold]")

    with console.status("[cyan]Stage 1/5: Parsing PDF with Docling...[/cyan]"):
        parse_pdf(pdf, ws, cfg.parser)
    console.print(f"[green]1/5 Parsed:[/green] {ws.parsed_md}")

    manifest = run_chunker(
        ws,
        cfg.chunker,
        title=title,
        author=author or cfg.packager.author,
        source_pdf=str(pdf.resolve()),
    )
    console.print(f"[green]2/5 Chunked:[/green] {len(manifest.chunks)} chunks")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        n_task = progress.add_task(f"3/5 Narrating ({cfg.narrator.model})...", total=len(manifest.chunks))
        _, n_stats = run_narrator(
            ws,
            cfg.narrator,
            force_code=force_code,
            on_progress=lambda d, t, lbl: progress.update(n_task, total=t, completed=d, description=f"3/5 {lbl}"),
        )
    console.print(
        f"[green]3/5 Narrated:[/green] {n_stats.llm_generated} generated, {n_stats.llm_cached} cached"
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        s_task = progress.add_task("4/5 Synthesizing with Kokoro...", total=len(manifest.chunks))
        _, s_stats = run_synthesizer(
            ws,
            cfg.synthesizer,
            on_progress=lambda d, t, lbl: progress.update(s_task, total=t, completed=d, description=f"4/5 {lbl}"),
        )
    console.print(
        f"[green]4/5 Synthesized:[/green] {s_stats.synthesized} new, {s_stats.skipped_cached} cached"
    )

    with console.status("[cyan]5/5 Packaging chaptered .m4b with FFmpeg...[/cyan]"):
        pkg = package_m4b(ws, cfg.packager, output_path=output, title=title, author=author)
    console.print(
        f"[bold green]5/5 Done![/bold green] {pkg.output_path} "
        f"({pkg.chapter_count} chapter(s), {_format_duration(pkg.total_duration_ms)})"
    )


@app.command("preview")
def cmd_preview(
    source: Path = typer.Argument(..., exists=True, help="Existing workspace directory or PDF file."),
    chapters: int = typer.Option(1, "--chapters", min=1, help="Number of chapters to include in preview."),
    max_code: Optional[int] = typer.Option(5, "--max-code", min=1, help="Maximum number of code/table/figure chunks."),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output preview .m4b path."),
    config: Optional[Path] = typer.Option(None, "--config", "-c", help="Path to config.yaml."),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Gemini model override."),
    voice: Optional[str] = typer.Option(None, "--voice", help="Primary Kokoro voice override."),
    code_voice: Optional[str] = typer.Option(None, "--code-voice", help="Code voice override."),
    signpost: Optional[SignpostMode] = typer.Option(None, "--signpost", help="Signpost mode override."),
) -> None:
    """Quickly build a trimmed preview audiobook (Chapter 1 / first N code blocks) to tune prompts & voices."""
    cfg = load_config(config)
    if model:
        cfg.narrator.model = model
    if voice:
        cfg.synthesizer.voice = voice
    if code_voice:
        cfg.synthesizer.code_voice = code_voice
    if signpost:
        cfg.synthesizer.signpost_mode = signpost

    if source.is_file() and source.suffix.lower() == ".pdf":
        base_ws = _workspace_for_pdf(source, cfg, None)
        parse_pdf(source, base_ws, cfg.parser)
        full_manifest = run_chunker(base_ws, cfg.chunker, source_pdf=str(source.resolve()))
    else:
        base_ws = _resolve_workspace(source)
        if not base_ws.chunks_json.exists():
            full_manifest = run_chunker(base_ws, cfg.chunker)
        else:
            full_manifest = load_manifest(base_ws.chunks_json)

    allowed_chapters = set(full_manifest.chapter_indices()[:chapters])
    selected = []
    llm_count = 0
    for chunk in full_manifest.chunks:
        if chunk.chapter_index not in allowed_chapters:
            continue
        if chunk.is_llm_narrated:
            if max_code is not None and llm_count >= max_code:
                continue
            llm_count += 1
        selected.append(chunk.model_copy(deep=True))

    preview_ws = WorkspacePaths(root=base_ws.root.parent / f"{base_ws.book_slug}_preview")
    preview_ws.ensure_dirs()
    preview_manifest = BookManifest(
        book_slug=preview_ws.book_slug,
        title=f"{full_manifest.title} (Preview)",
        author=full_manifest.author,
        source_pdf=full_manifest.source_pdf,
        chunks=selected,
    )
    save_manifest(preview_manifest, preview_ws.chunks_json)

    console.print(
        f"[cyan]Preview workspace:[/cyan] {preview_ws.root} "
        f"({len(selected)} chunks, {llm_count} LLM chunk(s))"
    )
    run_narrator(preview_ws, cfg.narrator)
    run_synthesizer(preview_ws, cfg.synthesizer)
    pkg = package_m4b(preview_ws, cfg.packager, output_path=output)
    console.print(
        f"[bold green]Preview ready:[/bold green] {pkg.output_path} "
        f"({_format_duration(pkg.total_duration_ms)})"
    )


@app.command("status")
def cmd_status(
    workspace: Path = typer.Argument(..., exists=True, file_okay=False, help="Book workspace directory."),
) -> None:
    """Display pipeline progress and artifact status for a book workspace."""
    ws = _resolve_workspace(workspace)
    table = Table(title=f"Code2Audio Workspace: {ws.book_slug}")
    table.add_column("Stage / Artifact", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Details")

    table.add_row(
        "1. Parsed Markdown",
        "Done" if ws.parsed_md.exists() else "Pending",
        f"{ws.parsed_md.stat().st_size:,} bytes" if ws.parsed_md.exists() else str(ws.parsed_md.name),
    )

    if ws.chunks_json.exists():
        m = load_manifest(ws.chunks_json)
        counts = ", ".join(f"{k}={v}" for k, v in sorted(m.counts_by_kind().items()))
        table.add_row("2. Chunks", "Done", f"{len(m.chunks)} chunks ({counts})")
    else:
        table.add_row("2. Chunks", "Pending", "02_chunks.json not created")

    if ws.script_json.exists():
        s = load_manifest(ws.script_json)
        narrated = sum(1 for c in s.chunks if c.spoken_text)
        synth_done = sum(1 for c in s.chunks if c.audio_path and (ws.audio_dir / c.audio_path).exists())
        table.add_row(
            "3. Narration Script",
            "Done" if narrated == len(s.chunks) else "Partial",
            f"{narrated}/{len(s.chunks)} chunks narrated",
        )
        table.add_row(
            "4. Synthesized WAVs",
            "Done" if synth_done == len(s.chunks) else "Partial",
            f"{synth_done}/{len(s.chunks)} WAVs ({_format_duration(s.total_duration_ms())})",
        )
    else:
        table.add_row("3. Narration Script", "Pending", "03_script.json not created")
        table.add_row("4. Synthesized WAVs", "Pending", "04_audio/ empty")

    table.add_row(
        "5. Audiobook (.m4b)",
        "Done" if ws.default_m4b.exists() else "Pending",
        f"{ws.default_m4b.stat().st_size / (1024 * 1024):.1f} MB" if ws.default_m4b.exists() else ws.default_m4b.name,
    )
    console.print(table)


if __name__ == "__main__":
    app()
