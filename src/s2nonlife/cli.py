"""Interface en ligne de commande : ``s2 --help``."""

from __future__ import annotations

from pathlib import Path

import typer
from loguru import logger

from s2nonlife import __version__
from s2nonlife.analytics.public_entity import PublicEntityResults, analyse_public_entity
from s2nonlife.config import RiskMarginParams, Settings, load_regulation, load_settings
from s2nonlife.controls.checks import check_triangle
from s2nonlife.ingestion import cas
from s2nonlife.ingestion.qrt_public import load_public_qrt
from s2nonlife.logging_setup import setup_logging
from s2nonlife.reporting.commentary import (
    comment_development_factors,
    comment_mack,
    comment_public_entity,
)
from s2nonlife.reserving import Triangle, mack

app = typer.Typer(help="Chaîne Solvabilité 2 non-vie.", no_args_is_help=True)


@app.command()
def version() -> None:
    """Affiche la version du package."""
    typer.echo(__version__)


@app.command()
def reserve(
    csv: Path = typer.Argument(..., exists=True, help="Triangle cumulé au format long."),
) -> None:
    """Chain Ladder et Mack sur un triangle CSV (colonnes origin, dev, value)."""
    setup_logging()
    result = mack(Triangle.from_csv(csv))
    table = result.summary().round(0)
    table["cv"] = result.summary()["cv"].round(3)
    typer.echo(table.to_string())
    typer.echo(f"\nRéserve totale : {result.cl.total_reserve:,.0f}")
    typer.echo(f"Erreur de Mack : {result.se_total:,.0f} (CV {result.cv_total:.1%})")
    typer.echo("\nCommentaire actuariel :")
    for line in comment_development_factors(result) + comment_mack(result):
        typer.echo(f"- {line}")


@app.command()
def run(
    closing: str = typer.Option(..., help="Arrêté, par exemple 2025Q4."),
    config_dir: Path = typer.Option(Path("config"), help="Dossier de configuration."),
) -> None:
    """Exécute la chaîne d'un arrêté (phase 1 : provisionnement et contrôles)."""
    settings = load_settings(closing, config_dir)
    run_id = setup_logging(
        settings.logging.level, settings.logging.json_format, settings.paths.logs
    )
    logger.info("Arrêté {} | config {} | run {}", closing, settings.config_hash, run_id)
    out_dir = settings.paths.outputs / closing
    out_dir.mkdir(parents=True, exist_ok=True)
    for source in settings.closing.triangles:
        tri = Triangle.from_csv(source.file, cumulative=source.cumulative)
        for finding in check_triangle(tri, source.name):
            logger.log(finding.severity.upper(), "[{}] {}", finding.rule, finding.message)
        result = mack(tri, extrapolate_last=settings.reserving.mack_extrapolate_last_sigma)
        table = result.summary()
        table.attrs.update(config_hash=settings.config_hash, run_id=run_id)
        table.to_csv(out_dir / f"reserves_{source.name}.csv")
        comments = comment_development_factors(result) + comment_mack(result)
        (out_dir / f"reserves_{source.name}_commentaire.md").write_text(
            "\n".join(f"- {c}" for c in comments) + "\n", encoding="utf-8"
        )
        logger.info(
            "{} : réserve {:,.0f}, erreur de Mack {:,.0f}",
            source.name,
            result.cl.total_reserve,
            result.se_total,
        )
    if settings.closing.public_data is not None:
        _public_entity(settings, config_dir, out_dir / "entite_publique")
    logger.success("Sorties écrites dans {}", out_dir)


def _public_entity(settings: Settings, config_dir: Path, out_dir: Path) -> PublicEntityResults:
    """Analyse de l'entité publique déclarée dans l'arrêté ; écrit tableaux et rapport."""
    pub = settings.closing.public_data
    if pub is None:
        raise typer.BadParameter("l'arrêté ne déclare pas de bloc public_data")
    qrt = load_public_qrt(pub.directory, pub.rfr_file)
    revised = RiskMarginParams(
        **load_regulation(config_dir / "regulation" / "sf_2027.yaml")["risk_margin"]
    )
    res = analyse_public_entity(settings, qrt, revised)
    out_dir.mkdir(parents=True, exist_ok=True)
    res.mack.summary().to_csv(out_dir / "mack_hors_queue.csv")
    res.cl.summary().to_csv(out_dir / "chain_ladder_avec_queue.csv")
    res.be_comparison.to_csv(out_dir / "be_par_survenance.csv")
    res.be.schedule().to_csv(out_dir / "be_echeancier.csv")
    res.nonlife_pr.table.to_csv(out_dir / "primes_reserves_nonvie.csv")
    res.health_pr.table.to_csv(out_dir / "primes_reserves_sante.csv")
    lines = [
        f"# {pub.entity} : analyse à partir des QRT publics",
        "",
        f"Source : {pub.source}. Configuration {settings.config_hash}.",
        "",
        "## Contrôles contre les chiffres publiés",
        "",
        "| Contrôle | Calculé | Publié | Statut |",
        "| --- | ---: | ---: | --- |",
    ]
    for c in res.checks:
        status = "OK" if c.ok else "ÉCART"
        fmt = "{:.2%}" if abs(c.published) < 10 else "{:,.0f}"
        computed, published = fmt.format(c.computed), fmt.format(c.published)
        lines.append(f"| {c.name} | {computed} | {published} | {status} |")
    for section, comments in comment_public_entity(res).items():
        lines += ["", f"## {section}", ""] + [f"- {c}" for c in comments]
    (out_dir / "rapport.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for c in res.checks:
        logger.log(
            "INFO" if c.ok else "WARNING", "[contrôle] {} : {}", c.name, "OK" if c.ok else "ÉCART"
        )
    return res


@app.command()
def abeille(
    closing: str = typer.Option("2025Q4", help="Arrêté portant le bloc public_data."),
    config_dir: Path = typer.Option(Path("config"), help="Dossier de configuration."),
) -> None:
    """Analyse Abeille IARD & Santé à partir de ses QRT publics (SFCR)."""
    settings = load_settings(closing, config_dir)
    setup_logging(settings.logging.level, settings.logging.json_format, settings.paths.logs)
    out_dir = settings.paths.outputs / closing / "entite_publique"
    res = _public_entity(settings, config_dir, out_dir)
    m = 1e6
    typer.echo(f"Réserve Chain Ladder (queue {res.tail:.4f}) : {res.cl.total_reserve / m:,.2f} M€")
    typer.echo(
        f"Mack hors queue : erreur {res.mack.se_total / m:,.2f} M€, CV {res.mack.cv_total:.2%}"
    )
    typer.echo(f"BE sinistres modèle / publié : {res.be_ratio:.1%}")
    typer.echo(f"Primes et réserves standard : {res.nonlife_pr.scr / m:,.2f} M€")
    typer.echo(f"SCR recalculé : {res.scr:,.0f} (publié {res.qrt.figure('scr_total'):,.0f})")
    typer.echo(f"Ratio de couverture : {res.own_funds.ratio:.2%}")
    typer.echo(f"Marge de risque 2027 estimée : {res.rm_revised_estimate / m:,.2f} M€")
    typer.echo(f"Rapport commenté : {out_dir / 'rapport.md'}")


@app.command("fetch-cas")
def fetch_cas(line: str = typer.Option("ppauto"), dest: Path = Path("data/raw")) -> None:
    """Télécharge un fichier de la base de provisionnement de la CAS."""
    setup_logging()
    path = cas.download(line, dest)
    logger.success("Fichier disponible : {}", path)


if __name__ == "__main__":
    app()
