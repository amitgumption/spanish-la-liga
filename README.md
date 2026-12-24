# Did empty stadiums kill home advantage?

La Liga (SP1) and Premier League (E0) results, 2018-19 to 2022-23, from
[football-data.co.uk](https://www.football-data.co.uk). Matches from June 2020
to May 2021 are labelled "Empty stadium", everything else "Fans present".

```bash
pip install pandas matplotlib
python home_advantage.py
```

Prints home/away win %, home advantage in points per game, yellow cards, a
bootstrap 95% range for the drop in home advantage, and Real Madrid's home and
away record, and whether home advantage came back when fans returned
(2021-22, 2022-23). Saves `home_advantage.png` and `home_advantage_phases.png`.

## Documents

- `docs/implementation_guide.pdf`: how the code and data are put together.
- `docs/results_brief.pdf`: results, hypotheses, limitations and interview questions.

The `.src.html` files and `style.css` are the sources; `python docs/build.py docs`
puts the styles and charts into the `.html` files, which are printed to PDF.
