"""Decorative, self-contained diagrams for M9's four landing compositions."""

LANDING_ART = {
    "operations": """
<div class="art art-flow" aria-hidden="true">
  <i class="art-flow-origin"></i><i class="art-flow-middle"></i><i class="art-flow-end"></i>
</div>""",
    "community": """
<div class="art art-network" aria-hidden="true">
  <i class="art-orbit"></i><i class="art-person"></i><i class="art-person"></i><i class="art-person"></i>
</div>""",
    "studio": """
<div class="art art-archive" aria-hidden="true">
  <i class="art-paper"></i><i class="art-photo"></i><i class="art-checklist"></i>
</div>""",
    "field": """
<div class="art art-route" aria-hidden="true">
  <i class="art-route-path"></i><i class="art-route-start"></i><i class="art-route-end"></i>
</div>""",
}

LANDING_ART_CSS = """
.art{position:relative;isolation:isolate;min-width:0;overflow:hidden;border-radius:var(--surface-radius);container-type:inline-size}
.art i{display:block;position:absolute}
.art-flow{height:clamp(112px,14vw,208px);background:var(--card);border:1px solid var(--line);
background-image:radial-gradient(color-mix(in srgb,var(--accent) 28%,transparent) 1px,transparent 1px);background-size:14px 14px}
.art-flow::before{content:"";position:absolute;left:18%;right:20%;top:48%;height:24%;border:2px solid var(--accent);border-top:0;border-radius:0 0 12px 12px}
.art-flow::after{content:"";position:absolute;left:50%;top:46%;height:26%;border-left:2px solid var(--accent)}
.art-flow-origin,.art-flow-middle,.art-flow-end{z-index:1;top:27%;width:25%;height:37%;border:1px solid var(--accent);background-color:var(--card);border-radius:8px}
.art-flow-origin{left:6%;background-image:repeating-linear-gradient(to bottom,transparent 0 25%,var(--tint) 25% 36%,transparent 36% 52%)}
.art-flow-middle{left:37%;background-image:radial-gradient(circle,var(--accent) 0 15%,var(--tint) 16% 36%,transparent 37%)}
.art-flow-end{left:68%;background-image:linear-gradient(var(--accent),var(--accent)),linear-gradient(var(--accent),var(--accent)),linear-gradient(var(--accent),var(--accent));background-size:12% 28%,12% 45%,12% 64%;background-position:28% 78%,50% 78%,72% 78%;background-repeat:no-repeat}

.service-lead{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.75fr);gap:clamp(12px,4vw,44px);align-items:center}
.art-network{min-height:126px;height:clamp(126px,17vw,225px);background:color-mix(in srgb,var(--card) 48%,var(--tint))}
.art-orbit{inset:12% 12%;border:2px dashed var(--accent);border-radius:50%;rotate:-14deg;opacity:.48}
.art-network::before,.art-network::after{content:"";position:absolute;border-radius:50%;background:var(--tint);width:9%;aspect-ratio:1;left:11%;top:22%}
.art-network::after{left:79%;top:69%;background:var(--accent);opacity:.55}
.art-person{width:min(25cqw,84px);aspect-ratio:1;top:30%;border-radius:50%;background:var(--accent);color:var(--button-ink)}
.art-person:nth-child(2){left:15%;transform:scale(.76)}
.art-person:nth-child(3){left:39%;top:18%;background:var(--card);color:var(--accent);box-shadow:0 10px 24px #57302325}
.art-person:nth-child(4){left:64%;top:37%;transform:scale(.77)}
.art-person::before,.art-person::after{content:"";position:absolute;background:currentColor;left:36%;top:20%;width:28%;aspect-ratio:1;border-radius:50%}
.art-person::after{left:24%;width:52%;height:27%;top:55%;border-radius:999px 999px 30% 30%}

.art-archive{height:clamp(126px,18vw,230px);margin-top:16px;background:var(--tint);
background-image:repeating-linear-gradient(90deg,transparent 0 calc(14% - 1px),color-mix(in srgb,var(--accent) 16%,transparent) calc(14% - 1px) 14%)}
.art-paper{inset:13% 23%;background:var(--card);border:1px solid var(--accent);border-radius:5px;rotate:-9deg}
.art-photo{inset:22% 46% 25% 15%;background:var(--card);border:1px solid var(--accent);border-radius:6px;rotate:7deg}
.art-photo::before{content:"";position:absolute;inset:12% 10% 23%;border-radius:2px;background:radial-gradient(circle at 74% 27%,var(--card) 0 8%,transparent 9%),linear-gradient(145deg,transparent 48%,var(--accent) 49%),linear-gradient(28deg,var(--accent) 0 38%,var(--tint) 39%)}
.art-checklist{inset:18% 16% 17% 51%;background:var(--card);border:1px solid var(--accent);border-radius:5px;rotate:9deg;
background-image:repeating-linear-gradient(to bottom,transparent 0 14%,var(--tint) 14% 18%,transparent 18% 29%);box-shadow:0 8px 18px #33258425}

.art-route{height:clamp(120px,16vw,210px);margin-bottom:16px;background:#1c3655;
background-image:linear-gradient(90deg,#ffffff18 1px,transparent 1px),linear-gradient(#ffffff18 1px,transparent 1px);
background-size:18px 18px;border:1px solid #61738a}
.art-route-path{left:23%;top:25%;width:54%;height:51%;border:3px dashed #b3d9fe;border-bottom:0;border-right:0;border-radius:16px 0 0 0}
.art-route-start,.art-route-end{width:14%;max-width:27px;aspect-ratio:1;border-radius:50%;background:#e1efff;border:4px solid #3265a2;left:20%;top:64%}
.art-route-end{left:73%;top:16%;background:#f7c057;border-color:#8a5a1a}
@media(max-width:560px){
 .service-lead{grid-template-columns:minmax(0,1fr)}
 .art-flow,.art-network,.art-archive,.art-route{height:132px;min-height:0}
}
"""
