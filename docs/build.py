import base64, pathlib, sys
d=pathlib.Path(sys.argv[1]); root=d.parent
css=(d/"style.css").read_text()
img=lambda p:"data:image/png;base64,"+base64.b64encode((root/p).read_bytes()).decode()
for n in ["implementation_guide","results_brief"]:
    s=(d/f"{n}.src.html").read_text().replace("/*CSS*/",css).replace("{{PHASES}}",img("home_advantage_phases.png")).replace("{{BARS}}",img("home_advantage.png"))
    (d/f"{n}.html").write_text(s)
