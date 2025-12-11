import pandas as pd

df = pd.read_csv("Brasileirao_Matches.csv")

df["datetime"] = pd.to_datetime(df["datetime"])
df = df.sort_values(["season", "datetime"]).reset_index(drop=True)

def compute_table(matches):
    teams = pd.concat([matches["home_team"], matches["away_team"]]).unique()
    table = pd.DataFrame(index=teams, columns=["points", "gf", "ga"], dtype=float).fillna(0)
    standings_history = []

    for _, row in matches.iterrows():
        home, away = row["home_team"], row["away_team"]
        hg, ag = row["home_goal"], row["away_goal"]

        table.loc[home, "gf"] += hg
        table.loc[home, "ga"] += ag
        table.loc[away, "gf"] += ag
        table.loc[away, "ga"] += hg

        if hg > ag:
            table.loc[home, "points"] += 3
        elif ag > hg:
            table.loc[away, "points"] += 3
        else:
            table.loc[home, "points"] += 1
            table.loc[away, "points"] += 1

        table_sorted = table.sort_values(["points", "gf", "ga"], ascending=[False, False, True]).copy()
        table_sorted["rank"] = range(1, len(table_sorted) + 1)

        standings_history.append(table_sorted["rank"].to_dict())

    return standings_history

all_standings = {}
for season in df["season"].unique():
    season_matches = df[df["season"] == season].reset_index(drop=True)
    all_standings[season] = compute_table(season_matches)

df["home_rank"] = 0
df["away_rank"] = 0

for season in df["season"].unique():

    sdf = df[df["season"] == season].reset_index(drop=True)
    standings = all_standings[season]

    home_r = []
    away_r = []

    for i in range(len(sdf)):
        home_r.append(standings[i][sdf.loc[i, "home_team"]])
        away_r.append(standings[i][sdf.loc[i, "away_team"]])

    df.loc[df["season"] == season, "home_rank"] = home_r
    df.loc[df["season"] == season, "away_rank"] = away_r

df["home_rank"] = df["home_rank"].astype(int)
df["away_rank"] = df["away_rank"].astype(int)

teams_threat_by_season = {}

for season, sdf in df.groupby("season"):
    sdf = sdf.reset_index(drop=True)

    if sdf["round"].max() < 30:
        continue

    idx_30 = sdf[sdf["round"] <= 30].index.max()
    rank_30 = all_standings[season][idx_30]

    threat = [team for team, r in rank_30.items() if 15 <= r <= 20]
    teams_threat_by_season[season] = threat

results = []

for season, sdf in df.groupby("season"):
    sdf = sdf.reset_index(drop=True)

    if season not in teams_threat_by_season:
        continue

    threat_teams = teams_threat_by_season[season]

    early = sdf[sdf["round"] <= 30]
    late = sdf[sdf["round"] > sdf["round"].max() - 8]

    for team in threat_teams:

        early_games = early[(early["home_team"] == team) | (early["away_team"] == team)]
        early_wins = (
            (early_games["home_team"] == team) & (early_games["home_goal"] > early_games["away_goal"])
        ) | (
            (early_games["away_team"] == team) & (early_games["away_goal"] > early_games["home_goal"])
        )
        winrate_early = early_wins.mean()

        late_games = late[(late["home_team"] == team) | (late["away_team"] == team)]
        late_wins = (
            (late_games["home_team"] == team) & (late_games["home_goal"] > late_games["away_goal"])
        ) | (
            (late_games["away_team"] == team) & (late_games["away_goal"] > late_games["home_goal"])
        )
        winrate_late = late_wins.mean()

        results.append({
            "season": season,
            "team": team,
            "winrate_early": winrate_early,
            "winrate_late": winrate_late,
        })

final_df = pd.DataFrame(results)
print("\n=== WINRATE TEAMS 15–20 ===\n")
print(final_df)

final_df["delta"] = final_df["winrate_late"] - final_df["winrate_early"]

media_early = final_df["winrate_early"].mean()
media_late = final_df["winrate_late"].mean()
media_delta = final_df["delta"].mean()

melhoram = (final_df["delta"] > 0).mean()
pioram = (final_df["delta"] < 0).mean()
iguais = (final_df["delta"] == 0).mean()

print("\n===================================================")
print("     RESUMO GERAL – TIMES 15–20 NA RODADA 30")
print("===================================================\n")

print(f"Média de winrate até a rodada 30:      {media_early:.3f}")
print(f"Média de winrate nas últimas 8 rodadas: {media_late:.3f}")
print(f"Variação média geral (late - early):    {media_delta:.3f}\n")

print("Proporção dos times:")
print(f" 🔼 Melhoram: {melhoram*100:.1f}%")
print(f" 🔽 Pioram:   {pioram*100:.1f}%")
print(f" ➖ Iguais:   {iguais*100:.1f}%\n")

if media_delta > 0:
    print("📈 **Conclusão:** Em média, times entre 15–20 na rodada 30 MELHORAM no final.")
elif media_delta < 0:
    print("📉 **Conclusão:** Em média, times entre 15–20 na rodada 30 PIORAM no final.")
else:
    print("➖ **Conclusão:** Não há melhora nem piora significativa em média.")
