"""
Game Mode System for filtering players by league and rating.
"""

from typing import List, Dict
import unicodedata
from app.models import Player

# Top 5 European Leagues
TOP_5_LEAGUES = [
    "Premier League",
    "La Liga",
    "Serie A",
    "Bundesliga",
    "Ligue 1"
]


def filter_classic_mode(players: List[Player]) -> List[Player]:
    """
    Filter players for Classic Mode:
    - Only players from Top 5 European Leagues
    - Only players with overall rating >= 75
    
    Args:
        players: List of all players
        
    Returns:
        Filtered list of players
    """
    filtered = []
    for player in players:
        if (player.league in TOP_5_LEAGUES and 
            player.overall >= 75):
            filtered.append(player)
    
    return filtered


def _normalize_token(value: str) -> str:
    """
    Normalize league names for comparison (remove accents, casing, spaces).
    """
    if not value:
        return ""
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return "".join(ch for ch in value.lower() if ch.isalnum())


def _slugify(value: str) -> str:
    """
    Create a slug identifier for countries/leagues.
    """
    base = _normalize_token(value)
    return base or value.lower().replace(" ", "-")


COUNTRY_LEAGUE_DEFINITIONS = [
    ("England", [
        {"label": "Premier League", "aliases": ["Premier League"], "league_ids": [13]},
        {"label": "EFL Championship", "aliases": ["Championship", "EFL Championship"], "league_ids": [14]},
        {"label": "EFL League One", "aliases": ["League One", "EFL League One"], "league_ids": [60]},
        {"label": "EFL League Two", "aliases": ["League Two", "EFL League Two"], "league_ids": [61]},
    ]),
    ("Italy", [
        {"label": "Serie A", "aliases": ["Serie A"], "league_ids": [31]},
        {"label": "Serie BKT", "aliases": ["Serie B", "Serie BKT"], "league_ids": [32]},
    ]),
    ("Spain", [
        {"label": "LaLiga", "aliases": ["La Liga", "Laliga"], "league_ids": [53]},
        {"label": "LaLiga 2", "aliases": ["La Liga 2", "Laliga 2"], "league_ids": [54]},
    ]),
    ("Germany", [
        {"label": "Bundesliga", "aliases": ["Bundesliga"], "league_ids": [19]},
        {"label": "2. Bundesliga", "aliases": ["2. Bundesliga", "2 Bundesliga"], "league_ids": [20]},
        {"label": "3. Liga", "aliases": ["3. Liga", "3 Liga"], "league_ids": [2076]},
    ]),
    ("France", [
        {"label": "Ligue 1", "aliases": ["Ligue 1"], "league_ids": [16]},
        {"label": "Ligue 2", "aliases": ["Ligue 2"], "league_ids": [17]},
    ]),
    ("Niederlande", [
        {"label": "Eredivisie", "aliases": ["Eredivisie"], "league_ids": [10]},
    ]),
    ("Portugal", [
        {"label": "Liga Portugal", "aliases": ["Primeira Liga", "Liga Portugal"], "league_ids": [308]},
    ]),
    ("Belgien", [
        {"label": "Jupiler Pro League", "aliases": ["Pro League", "Jupiler Pro League"], "league_ids": [4]},
    ]),
    ("Türkei", [
        {"label": "Trendyol Süper Lig", "aliases": ["Süper Lig", "Super Lig", "Trendyol Super Lig"], "league_ids": [68]},
    ]),
    ("Polen", [
        {"label": "Ekstraklasa", "aliases": ["Ekstraklasa"], "league_ids": [66]},
    ]),
    ("Schottland", [
        {"label": "Scottish Premiership", "aliases": ["Premiership", "Scottish Premiership"], "league_ids": [50]},
    ]),
    ("Dänemark", [
        {"label": "3F Superliga", "aliases": ["Superliga", "3F Superliga"], "league_ids": [1]},
    ]),
    ("Schweiz", [
        {"label": "Credit Suisse Super League", "aliases": ["Super League", "Swiss Super League"], "league_ids": [189]},
    ]),
    ("Österreich", [
        {"label": "Österreichische Bundesliga", "aliases": ["Bundesliga", "Austrian Bundesliga"], "league_ids": [80]},
    ]),
    ("Griechenland", [
        {"label": "Stoiximan Super League", "aliases": ["Super League", "Greek Super League", "Stoiximan Super League"], "league_ids": [63]},
    ]),
    ("Schweden", [
        {"label": "Allsvenskan", "aliases": ["Allsvenskan"], "league_ids": [56]},
    ]),
    ("Norwegen", [
        {"label": "Eliteserien", "aliases": ["Eliteserien"], "league_ids": [41]},
    ]),
    ("Rumänien", [
        {"label": "SuperLiga", "aliases": ["Liga I", "SuperLiga"], "league_ids": [330]},
    ]),
    ("Irland", [
        {"label": "League of Ireland Premier Division", "aliases": ["Premier Division", "League of Ireland Premier Division"], "league_ids": [65]},
    ]),
    ("Argentinien", [
        {"label": "Liga Profesional de Fútbol", "aliases": ["Liga Profesional de Futbol"], "league_ids": [353]},
    ]),
    ("Brasilien", [
        {"label": "Campeonato Brasileiro Série A", "aliases": ["Série A", "Serie A Brazil"], "league_ids": [7]},
    ]),
    ("USA", [
        {"label": "Major League Soccer", "aliases": ["Major League Soccer", "MLS"], "league_ids": [39]},
    ]),
    ("Japan", [
        {"label": "J1 League", "aliases": ["J1 League", "Meiji Yasuda J1"], "league_ids": []},
    ]),
    ("Saudi-Arabien", [
        {"label": "Saudi Pro League", "aliases": ["Pro League", "Saudi Pro League"], "league_ids": [350]},
    ]),
    ("Südkorea", [
        {"label": "K League 1", "aliases": ["K League 1", "K-League 1"], "league_ids": [83]},
    ]),
    ("China", [
        {"label": "Chinese Super League", "aliases": ["Super League", "Chinese Super League"], "league_ids": [2012]},
    ]),
    ("Mexiko", [
        {"label": "Liga MX", "aliases": ["Liga MX", "Primera Division Mexico"], "league_ids": []},
    ]),
]


def _build_league_lookup():
    lookup = {}
    for country, leagues in COUNTRY_LEAGUE_DEFINITIONS:
        for league in leagues:
            key = _slugify(f"{country}-{league['label']}")
            league["key"] = key
            league["country"] = country
            league["normalized_label"] = _normalize_token(league["label"])
            league["normalized_aliases"] = {_normalize_token(name) for name in league.get("aliases", []) if name}
            lookup[key] = league
    return lookup


LEAGUE_KEY_LOOKUP = _build_league_lookup()


def build_country_league_options(players: List[Player]) -> List[Dict]:
    """
    Prepare UI data for country -> leagues with player counts.
    """
    count_by_id: Dict[int, int] = {}
    count_by_name: Dict[str, int] = {}
    for player in players:
        count_by_id[player.league_id] = count_by_id.get(player.league_id, 0) + 1
        normalized = _normalize_token(player.league)
        if normalized:
            count_by_name[normalized] = count_by_name.get(normalized, 0) + 1
    
    country_rows = []
    for country, leagues in COUNTRY_LEAGUE_DEFINITIONS:
        items = []
        country_total = 0
        for league in leagues:
            total = 0
            for lid in league.get("league_ids", []):
                total += count_by_id.get(lid, 0)
            if not total and not league.get("league_ids") and league["normalized_aliases"]:
                total = sum(count_by_name.get(name, 0) for name in league["normalized_aliases"])
            country_total += total
            items.append({
                "label": league["label"],
                "key": league["key"],
                "count": total
            })
        country_rows.append({
            "country": country,
            "slug": _slugify(country),
            "total": country_total,
            "leagues": items
        })
    return country_rows


def _player_matches_league(player: Player, matcher: Dict) -> bool:
    if matcher["league_ids"] and player.league_id in matcher["league_ids"]:
        return True
    name_norm = _normalize_token(player.league)
    tokens = set()
    if matcher.get("normalized_label"):
        tokens.add(matcher["normalized_label"])
    tokens.update(matcher["normalized_aliases"])
    return bool(name_norm and name_norm in tokens)


def filter_custom_mode(players: List[Player], selected_league_keys: List[str],
                       min_rating: int = 0) -> List[Player]:
    """
    Filter players for Custom Mode using predefined league keys.
    """
    matchers = []
    seen = set()
    for key in selected_league_keys or []:
        if key in seen:
            continue
        seen.add(key)
        matcher = LEAGUE_KEY_LOOKUP.get(key)
        if matcher:
            matchers.append(matcher)
    
    if not matchers:
        return []
    
    filtered = []
    for player in players:
        if player.overall < min_rating:
            continue
        for matcher in matchers:
            if _player_matches_league(player, matcher):
                filtered.append(player)
                break
    return filtered

