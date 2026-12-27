#!/usr/bin/env python3
"""Responsive, dual-theme browser audit with a bounded AI repair handshake.

The runner never accepts or stores a raw user prompt. It builds agent tasks
from sanitized technical findings and only re-verifies after a fresh,
validated success signal from the configured coding agent.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

try:
    from playwright.sync_api import Page, sync_playwright
except ImportError:  # pragma: no cover
    Page = Any
    sync_playwright = None

GUIDE_TOKENS = (
    "--page", "--surface", "--surface-soft", "--surface-warm", "--ink",
    "--body", "--muted", "--line", "--line-strong", "--accent",
    "--accent-hover", "--accent-ink", "--navy", "--success", "--link",
    "--link-hover", "--header-bg", "--header-border", "--nav-link",
    "--nav-link-hover", "--selection-bg", "--toc-bg", "--toc-text",
    "--toc-muted", "--toc-hover-bg", "--toc-active-bg", "--toc-active-ink",
    "--step-bg", "--step-ink", "--note-bg", "--note-ink", "--note-strong",
    "--focus",
)
APP_TOKENS = (
    "--bg", "--panel", "--panel-2", "--line", "--line-soft", "--ink",
    "--ink-2", "--muted", "--accent", "--accent-hover", "--on-accent",
    "--focus", "--focus-ring", "--field", "--frame", "--scrim", "--veil",
)
GUIDE_THEME_PAIRS = (
    "--page", "--surface", "--surface-soft", "--ink", "--body", "--muted",
    "--line", "--accent", "--link", "--header-bg", "--toc-bg",
)
APP_THEME_PAIRS = (
    "--bg", "--panel", "--panel-2", "--ink", "--ink-2", "--muted",
    "--line", "--accent", "--field",
)

LAYOUT_SCRIPT = r"""
() => {
  const visible = (node) => {
    const s = getComputedStyle(node), r = node.getBoundingClientRect();
    return s.display !== "none" && s.visibility !== "hidden" &&
      Number(s.opacity) > 0 && r.width > 0 && r.height > 0;
  };
  const selector = (node) => node.id ? "#" + node.id :
    node.tagName.toLowerCase() + ([...node.classList].slice(0, 2).map(x => "." + x).join(""));
  const controls = [...document.querySelectorAll(
    "a,button,input,select,textarea,summary,[role='button'],[tabindex]:not([tabindex='-1'])"
  )].filter(visible);
  const boxes = controls.map(node => {
    const r = node.getBoundingClientRect();
    const fragments=[...node.getClientRects()].filter(rect=>rect.width>0&&rect.height>0)
      .map(rect=>({x:rect.left,y:rect.top,right:rect.right,bottom:rect.bottom,
        width:rect.width,height:rect.height}));
    return {node, sel: selector(node), x:r.left, y:r.top, right:r.right,
      bottom:r.bottom, width:r.width, height:r.height, fragments};
  });
  const overlaps = [];
  for (let i=0; i<boxes.length; i++) for (let j=i+1; j<boxes.length; j++) {
    const a=boxes[i], b=boxes[j];
    if (a.node.contains(b.node) || b.node.contains(a.node)) continue;
    let maximumRatio=0,maximumPair=null;
    for(const ra of a.fragments)for(const rb of b.fragments){
      const w=Math.max(0,Math.min(ra.right,rb.right)-Math.max(ra.x,rb.x));
      const h=Math.max(0,Math.min(ra.bottom,rb.bottom)-Math.max(ra.y,rb.y));
      const area=w*h,smaller=Math.min(ra.width*ra.height,rb.width*rb.height);
      const ratio=smaller>0?area/smaller:0;
      if(ratio>maximumRatio){maximumRatio=ratio;maximumPair={a:ra,b:rb};}
    }
    if(maximumRatio>0.12&&maximumPair){
      const box=item=>({left:Math.round(item.x),top:Math.round(item.y),
        right:Math.round(item.right),bottom:Math.round(item.bottom)});
      overlaps.push({first:a.sel,firstParent:selector(a.node.parentElement),
        firstHref:a.node.tagName==="A"?(new URL(a.node.href)).pathname:null,
        firstBox:box(maximumPair.a),second:b.sel,secondParent:selector(b.node.parentElement),
        secondHref:b.node.tagName==="A"?(new URL(b.node.href)).pathname:null,
        secondBox:box(maximumPair.b),intersection_ratio:Math.round(maximumRatio*100)/100});
    }
  }
  const clipped=[];
  for (const b of boxes) {
    let scrollParent=b.node.parentElement, inScrollableRail=false;
    while(scrollParent&&scrollParent!==document.body&&scrollParent!==document.documentElement){
      const scrollStyle=getComputedStyle(scrollParent);
      if(["auto","scroll"].includes(scrollStyle.overflowX)&&
          scrollParent.scrollWidth>scrollParent.clientWidth+2){inScrollableRail=true;break;}
      scrollParent=scrollParent.parentElement;
    }
    if (b.x < -2 || b.right > innerWidth+2) {
      if(!inScrollableRail)clipped.push({selector:b.sel,left:Math.round(b.x),right:Math.round(b.right),viewport:innerWidth});
      continue;
    }
    let p=b.node.parentElement;
    while (p && p!==document.body && p!==document.documentElement) {
      const s=getComputedStyle(p), r=p.getBoundingClientRect();
      const cx=["hidden","clip"].includes(s.overflowX);
      const cy=["hidden","clip"].includes(s.overflowY);
      if ((cx && (b.x<r.left-1 || b.right>r.right+1)) ||
          (cy && (b.y<r.top-1 || b.bottom>r.bottom+1))) {
        clipped.push({selector:b.sel,clippedBy:selector(p)}); break;
      }
      p=p.parentElement;
    }
  }
  const missingNames=[];
  for (const n of controls) {
    const img=n.querySelector("img[alt]");
    const name=(n.getAttribute("aria-label")||n.getAttribute("title")||n.innerText||
      n.value||(img&&img.alt)||"").trim();
    if (!name && !n.closest("label")) missingNames.push(selector(n));
  }
  const ids=[...document.querySelectorAll("[id]")].map(n=>n.id);
  const duplicateIds=ids.filter((id,i)=>ids.indexOf(id)!==i);
  const brokenAnchors=[...document.querySelectorAll("a[href^='#']")]
    .map(a=>a.getAttribute("href").slice(1)).filter(id=>id&&!document.getElementById(id));
  const rootStyle=getComputedStyle(document.documentElement);
  const bodyStyle=getComputedStyle(document.body);
  const isApp=!!document.querySelector("#themeToggle");
  const source=isApp?bodyStyle:rootStyle;
  const required=isApp?__APP_TOKENS__:__GUIDE_TOKENS__;
  const tokens={}, missingTokens=[];
  for(const name of required){const value=source.getPropertyValue(name).trim();tokens[name]=value;if(!value)missingTokens.push(name);}
  const theme=isApp?(document.body.classList.contains("light")?"light":
    document.body.classList.contains("dark")?"dark":"unknown"):
    (document.documentElement.dataset.theme||"unknown");
  const contrast=[], samples=[...document.querySelectorAll(
    "h1,h2,h3,p,li,a,button,label,small,summary,dt,dd,th,td,.lead,.note"
  )].filter(n=>visible(n)&&((n.innerText||n.textContent||"").trim().length>0));
  let manualContrast=0;
  for(const node of samples.slice(0,180)){
    const fg=getComputedStyle(node).color; let current=node,bg=null,bgOverlay=null,gradient=false,opaqueGradient=false;
    const knownGradientRegion = node.closest(".hero");
    if (knownGradientRegion) { gradient=true; opaqueGradient=true; }
    while(current&&current!==document.documentElement){
      const style=getComputedStyle(current);
      const hasGradient=style.backgroundImage&&style.backgroundImage!=="none";
      if(hasGradient){
        gradient=true;
        if(current!==document.body){opaqueGradient=true;break;}
      }
      const match=style.backgroundColor.match(/rgba?\(([^)]+)\)/);
      if(match){
        const parts=match[1].split(/[,/ ]+/).filter(Boolean);
        const alpha=parts.length>=4?Number(parts[3]):1;
        if(alpha>0.01){
          if(alpha>0.98){bg=style.backgroundColor;break;}
          if(!bgOverlay)bgOverlay=style.backgroundColor;
        }
      }
      current=current.parentElement;
    }
    if(gradient)manualContrast++;
    if(bg&&!opaqueGradient){const style=getComputedStyle(node);contrast.push({selector:selector(node),
      foreground:fg,background:bg,backgroundOverlay:bgOverlay,font_size:style.fontSize,
      font_weight:style.fontWeight,backgroundIncludesGradient:gradient});}
  }
  const layers=[...document.querySelectorAll("body *")].filter(visible)
    .map(node=>({node,style:getComputedStyle(node)}))
    .filter(x=>["fixed","sticky"].includes(x.style.position))
    .map(x=>({selector:selector(x.node),position:x.style.position,z_index:x.style.zIndex})).slice(0,30);
  const regions=[...document.querySelectorAll(
    "header,.wrap,main,.hero,.hero-copy,.hero-preview,.content-layout,.policy-layout,.toc,.guide,.policy-content,.site-footer,.footer-inner,.nav"
  )].filter(visible).map(node=>{
    const r=node.getBoundingClientRect(),s=getComputedStyle(node);
    return {selector:selector(node),x:Math.round(r.x),y:Math.round(r.y),
      width:Math.round(r.width),height:Math.round(r.height),display:s.display,
      gap:s.gap,gridColumns:s.gridTemplateColumns,alignItems:s.alignItems,
      justifyContent:s.justifyContent,padding:s.padding,margin:s.margin,
      position:s.position,zIndex:s.zIndex,overflowX:s.overflowX,overflowY:s.overflowY};
  });
  const toggle=document.querySelector("[data-theme-toggle],#themeToggle");
  return {
    title:document.title,theme,colorScheme:rootStyle.colorScheme,isApp,tokenValues:tokens,missingTokens,
    pageWidth:document.documentElement.scrollWidth,viewportWidth:innerWidth,
    horizontalOverflow:document.documentElement.scrollWidth>innerWidth+1,
    overlapCandidates:overlaps.slice(0,60),clippedControls:clipped.slice(0,40),
    missingAccessibleNames:missingNames.slice(0,40),duplicateIds:[...new Set(duplicateIds)],
    brokenAnchors:[...new Set(brokenAnchors)],mainCount:document.querySelectorAll("main").length,
    toggleFound:!!toggle,controlCount:controls.length,contrastSamples:contrast.slice(0,180),
    manualContrastReviewCount:manualContrast,stickyLayers:layers,layoutRegions:regions,
    bodyTextLength:document.body.innerText.length,linkCount:document.querySelectorAll("a").length,
    inputCount:document.querySelectorAll("input,select,textarea").length
  };
}
""".replace("__APP_TOKENS__", json.dumps(APP_TOKENS)).replace(
    "__GUIDE_TOKENS__", json.dumps(GUIDE_TOKENS)
)


def safe_url(value: str) -> str:
    """Remove query parameters and fragments from diagnostic URLs."""
    try:
        parts = urlsplit(value)
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    except ValueError:
        return "[invalid-url]"


def safe_text(value: str, limit: int = 260) -> str:
    """Bound technical diagnostics and redact common credential-shaped values."""
    value = re.sub(r"https?://[^\s)]+", lambda m: safe_url(m.group(0)), value or "")
    value = re.sub(r"(?i)(token|password|secret|authorization)=\S+", r"\1=[redacted]", value)
    return re.sub(r"[\r\n\t]+", " ", value)[:limit]


def parse_rgb(value: str) -> tuple[float, float, float, float] | None:
    match = re.search(r"rgba?\(([^)]+)\)", value or "")
    if not match:
        return None
    parts = [x for x in re.split(r"[,/ ]+", match.group(1).strip()) if x]
    if len(parts) < 3:
        return None
    try:
        rgb = [max(0.0, min(255.0, float(x))) for x in parts[:3]]
        alpha = float(parts[3]) if len(parts) > 3 else 1.0
        return rgb[0], rgb[1], rgb[2], max(0.0, min(1.0, alpha))
    except ValueError:
        return None


def relative_luminance(rgb: tuple[float, float, float]) -> float:
    channels=[]
    for component in rgb:
        value=component/255.0
        channels.append(value/12.92 if value<=0.04045 else ((value+0.055)/1.055)**2.4)
    return 0.2126*channels[0]+0.7152*channels[1]+0.0722*channels[2]


def contrast_ratio(foreground: str, background: str,
                  background_overlay: str | None = None) -> float | None:
    fg,bg=parse_rgb(foreground),parse_rgb(background)
    if fg is None or bg is None:return None
    bg_rgb=tuple(bg[i]*bg[3]+255*(1-bg[3]) for i in range(3)) if bg[3]<1 else bg[:3]
    if background_overlay:
        overlay=parse_rgb(background_overlay)
        if overlay:
            bg_rgb=tuple(overlay[i]*overlay[3]+bg_rgb[i]*(1-overlay[3]) for i in range(3))
    fg_rgb=tuple(fg[i]*fg[3]+bg_rgb[i]*(1-fg[3]) for i in range(3)) if fg[3]<1 else fg[:3]
    first,second=relative_luminance(fg_rgb),relative_luminance(bg_rgb)
    return (max(first,second)+0.05)/(min(first,second)+0.05)


def contrast_findings(samples: list[dict[str, Any]], route: str, width: int,
                      theme: str) -> list[dict[str, Any]]:
    findings=[]
    for sample in samples:
        ratio=contrast_ratio(sample.get("foreground",""),sample.get("background",""),sample.get("backgroundOverlay"))
        if ratio is None:continue
        try: size=float(str(sample.get("font_size","16px")).replace("px",""))
        except ValueError:size=16
        weight=str(sample.get("font_weight","400"))
        large=size>=24 or (size>=18.66 and weight in {"600","700","800","900","bold"})
        threshold=3.0 if large else 4.5
        if ratio+0.01<threshold:
            findings.append({"severity":"warning","category":"text_contrast","route":route,
                "viewport":width,"theme":theme,"selector":sample.get("selector","unknown"),
                "ratio":round(ratio,2),"required":threshold,
                "foreground":sample.get("foreground"),"background":sample.get("background")})
    return findings


def slug(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+","-",value.strip("/"))[:60] or "home"


def finding(severity: str, category: str, route: str, width: int,
            theme: str, **details: Any) -> dict[str, Any]:
    value={"severity":severity,"category":category,"route":route,"viewport":width,"theme":theme}
    value.update(details)
    return value


def theme_state(page: Page) -> dict[str, Any]:
    return page.evaluate("""() => ({
      theme: document.documentElement.dataset.theme ||
        (document.body.classList.contains('light') ? 'light' :
         document.body.classList.contains('dark') ? 'dark' : 'unknown'),
      stored: localStorage.getItem('vtf-theme'),
      scheme: getComputedStyle(document.documentElement).colorScheme
    })""")


def test_theme_control(page: Page, expected: str, route: str, width: int) -> list[dict[str, Any]]:
    issues=[]
    toggle=page.locator("[data-theme-toggle],#themeToggle").first
    try:
        if toggle.count()==0:return [finding("error","theme_toggle_missing",route,width,expected)]
        before=page.evaluate("""() => ({
          url:location.href,title:document.title,main:document.querySelectorAll('main').length,
          textLength:document.body.innerText.length,links:document.querySelectorAll('a').length,
          inputs:document.querySelectorAll('input,select,textarea').length
        })""")
        toggle.click(timeout=3000)
        state=theme_state(page)
        opposite="light" if expected=="dark" else "dark"
        if state["theme"]!=opposite or state["stored"]!=opposite:
            issues.append(finding("error","theme_switch_or_persistence_failed",route,width,expected,
                                  observed=state["theme"]))
        toggle.click(timeout=3000)
        restored=theme_state(page)
        if restored["theme"]!=expected or restored["stored"]!=expected:
            issues.append(finding("error","theme_restore_failed",route,width,expected,
                                  observed=restored["theme"]))
        after=page.evaluate("""() => ({
          url:location.href,title:document.title,main:document.querySelectorAll('main').length,
          textLength:document.body.innerText.length,links:document.querySelectorAll('a').length,
          inputs:document.querySelectorAll('input,select,textarea').length
        })""")
        if before!=after:issues.append(finding("error","theme_state_parity_failed",route,width,expected))
    except Exception as exc:
        issues.append(finding("error","theme_interaction_failed",route,width,expected,
                              detail=safe_text(type(exc).__name__+": "+str(exc))))
    return issues


def run_audit(base_url: str, paths: list[str], widths: list[int], themes: list[str],
              height: int, outdir: Path, stage: str, full_page: bool) -> dict[str, Any]:
    if sync_playwright is None:
        raise RuntimeError("Playwright is not installed. Install requirements-ui-audit.txt.")
    findings=[];captures=[];checks=[];fingerprints={}
    base_host=urlsplit(base_url).netloc
    outdir.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for route in paths:
            for theme in themes:
                for width in widths:
                    context=browser.new_context(viewport={"width":width,"height":height},
                        device_scale_factor=1,color_scheme=theme,reduced_motion="reduce")
                    context.add_init_script(
                        "try{localStorage.setItem('vtf-theme',"+json.dumps(theme)+")}catch(e){}"
                    )
                    page=context.new_page();page_errors=[]

                    def on_page_error(exc: Exception) -> None:
                        page_errors.append(finding("error","javascript_page_error",route,width,theme,
                            detail=safe_text(type(exc).__name__+": "+str(exc))))

                    def on_console_error(msg: Any) -> None:
                        if msg.type != "error":
                            return
                        host = urlsplit((msg.location or {}).get("url", "")).netloc
                        severity = "warning" if host and host != base_host else "error"
                        page_errors.append(finding(severity,"console_error",route,width,theme,
                            source_host=host or "unknown",detail=safe_text(msg.text)))

                    def on_request_failed(req: Any) -> None:
                        third_party = urlsplit(req.url).netloc != base_host
                        page_errors.append(finding("warning" if third_party else "error",
                            "third_party_request_failed" if third_party else "request_failed",
                            route,width,theme,url=safe_url(req.url),
                            detail=safe_text(req.failure or "failed")))

                    def on_response_error(res: Any) -> None:
                        if res.status < 400:
                            return
                        third_party = urlsplit(res.url).netloc != base_host
                        page_errors.append(finding("warning" if third_party else "error",
                            "third_party_http_error" if third_party else "http_error_response",
                            route,width,theme,status=res.status,url=safe_url(res.url)))

                    page.on("pageerror",on_page_error)
                    page.on("console",on_console_error)
                    page.on("requestfailed",on_request_failed)
                    page.on("response",on_response_error)
                    try:
                        response=page.goto(urljoin(base_url.rstrip("/")+"/",route.lstrip("/")),
                                           wait_until="domcontentloaded",timeout=45000)
                        page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
                        page.wait_for_timeout(180)
                        snap=page.evaluate(LAYOUT_SCRIPT)
                        if response is not None and response.status>=400:
                            findings.append(finding("error","route_http_error",route,width,theme,status=response.status))
                        if snap["theme"]!=theme:
                            findings.append(finding("error","theme_state_mismatch",route,width,theme,observed=snap["theme"]))
                        if snap["colorScheme"]!=theme:
                            findings.append(finding("error","native_color_scheme_mismatch",route,width,theme,
                                                    observed=snap["colorScheme"]))
                        if snap["missingTokens"]:
                            findings.append(finding("error","incomplete_theme_tokens",route,width,theme,
                                                    missing=snap["missingTokens"]))
                        if snap["horizontalOverflow"]:
                            findings.append(finding("error","horizontal_page_overflow",route,width,theme,
                                                    page_width=snap["pageWidth"]))
                        if snap["duplicateIds"]:
                            findings.append(finding("error","duplicate_ids",route,width,theme,ids=snap["duplicateIds"][:20]))
                        if snap["brokenAnchors"]:
                            findings.append(finding("error","broken_in_page_anchors",route,width,theme,
                                                    anchors=snap["brokenAnchors"][:20]))
                        if snap["missingAccessibleNames"]:
                            findings.append(finding("warning","interactive_control_without_name",route,width,theme,
                                selectors=snap["missingAccessibleNames"][:20]))
                        if snap["mainCount"]!=1:
                            findings.append(finding("warning","main_landmark_count",route,width,theme,count=snap["mainCount"]))
                        for item in snap["overlapCandidates"]:
                            findings.append(finding("warning","interactive_overlap_candidate",route,width,theme,**item))
                        for item in snap["clippedControls"]:
                            findings.append(finding("error","interactive_control_clipped",route,width,theme,**item))
                        findings.extend(contrast_findings(snap["contrastSamples"],route,width,theme))
                        if snap["manualContrastReviewCount"]:
                            findings.append(finding("info","gradient_contrast_manual_review",route,width,theme,
                                                    candidates=snap["manualContrastReviewCount"]))
                        findings.extend(test_theme_control(page,theme,route,width))
                        page.evaluate("""theme => {
                          if (document.documentElement.dataset.theme) document.documentElement.dataset.theme=theme;
                          else { document.body.classList.toggle('dark',theme==='dark');
                                 document.body.classList.toggle('light',theme==='light'); }
                          document.documentElement.style.colorScheme=theme;
                          try{localStorage.setItem('vtf-theme',theme)}catch(e){}
                        }""",theme)
                        shot=outdir/"{}-{}-{}w-{}.png".format(slug(route),theme,width,stage)
                        page.screenshot(path=str(shot),full_page=full_page,animations="disabled")
                        captures.append(str(shot))
                        checks.append({"route":route,"viewport":width,"height":height,"theme":theme,
                            "status":response.status if response else None,"snapshot":snap,"screenshot":shot.name})
                        fingerprints[(route,width,theme)]=snap["tokenValues"]
                    except Exception as exc:
                        findings.append(finding("error","browser_audit_exception",route,width,theme,
                            detail=safe_text(type(exc).__name__+": "+str(exc))))
                    findings.extend(page_errors)
                    context.close()
        browser.close()
    for route in paths:
        for width in widths:
            dark=fingerprints.get((route,width,"dark"));light=fingerprints.get((route,width,"light"))
            if dark is None or light is None:continue
            pairs=APP_THEME_PAIRS if route.endswith("/app.html") else GUIDE_THEME_PAIRS
            same=[name for name in pairs if dark.get(name)==light.get(name)]
            if same:findings.append(finding("error","theme_palette_not_distinct",route,width,"both",
                                              identical_tokens=same))
    dedup={json.dumps(item,sort_keys=True):item for item in findings}
    findings=list(dedup.values())
    return {"stage":stage,"timestamp_utc":datetime.now(timezone.utc).isoformat(),
        "base_url":safe_url(base_url),"routes":paths,"widths":widths,"themes":themes,
        "checks":checks,"screenshots":captures,"findings":findings,
        "error_count":sum(x["severity"]=="error" for x in findings),
        "warning_count":sum(x["severity"]=="warning" for x in findings),
        "info_count":sum(x["severity"]=="info" for x in findings)}


def actionable_findings(report: dict[str, Any]) -> list[dict[str, Any]]:
    ignored={"third_party_request_failed","third_party_http_error","gradient_contrast_manual_review"}
    return [x for x in report["findings"] if x["severity"] in {"error","warning"}
            and x["category"] not in ignored]


def write_reports(report: dict[str, Any], outdir: Path) -> None:
    outdir.mkdir(parents=True,exist_ok=True)
    (outdir/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    lines=["# UI audit report","","- Stage: {}".format(report["stage"]),
        "- UTC: {}".format(report["timestamp_utc"]),"- Base URL: {}".format(report["base_url"]),
        "- Routes: {}".format(", ".join(report["routes"])),"- Widths: {}".format(", ".join(map(str,report["widths"]))),
        "- Themes: {}".format(", ".join(report["themes"])),"- Browser combinations: {}".format(len(report["checks"])),
        "- Screenshots: {}".format(len(report["screenshots"])),"- Errors: {}".format(report["error_count"]),
        "- Warnings: {}".format(report["warning_count"]),"- Manual-review notes: {}".format(report["info_count"]),
        "","## Findings",""]
    if not report["findings"]:lines.append("No automated findings.")
    for item in report["findings"]:
        rest=["{}={}".format(k,v) for k,v in item.items()
              if k not in {"severity","category","route","viewport","theme"}]
        lines.append("- {} / {} — route {}, {}px, theme {}{}".format(
            item["severity"],item["category"],item["route"],item["viewport"],item["theme"],
            ("; "+"; ".join(rest)) if rest else ""))
    lines.extend(["","## Screenshot artifacts",""])
    lines.extend("- {}".format(Path(x).name) for x in report["screenshots"])
    lines.extend(["","Geometry heuristics are candidate findings, not visual proof.",
                  "Gradient, image, overlay and pseudo-element contrast requires screenshot review.",""])
    (outdir/"report.md").write_text("\n".join(lines),encoding="utf-8")


def validate_signal_shape(signal: dict[str, Any], run_id: str, pass_number: int) -> None:
    required=("playbook_updated","playbook_fetched_back","target_context_updated","target_worktree_ready")
    if signal.get("schema_version")!=1:raise ValueError("Unsupported agent signal schema.")
    if signal.get("run_id")!=run_id or signal.get("pass")!=pass_number:
        raise ValueError("Agent signal run/pass does not match the active audit.")
    if signal.get("status")!="success":raise ValueError("Agent signal did not report success.")
    if any(signal.get(name) is not True for name in required):
        raise ValueError("Agent signal is missing a required context or worktree success flag.")
    if not re.fullmatch(r"[0-9a-fA-F]{40}",str(signal.get("playbook_commit",""))):
        raise ValueError("Agent signal must include a full central playbook commit SHA.")
    target=signal.get("target_commit")
    if target is not None and not re.fullmatch(r"[0-9a-fA-F]{40}",str(target)):
        raise ValueError("target_commit must be null or a full 40-character SHA.")
    summary=str(signal.get("summary",""))
    if len(summary)>500 or re.search(r"(?i)password|secret|token=|authorization:",summary):
        raise ValueError("Agent signal summary is oversized or sensitive-looking.")


def verify_playbook_commit(repo: str, commit: str, timeout: int = 15) -> bool:
    """Verify the commit is reachable from the central repository's main branch."""
    url="https://api.github.com/repos/{}/compare/{}...main".format(quote(repo,safe="/"),commit)
    headers={"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"}
    token=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:headers["Authorization"]="Bearer "+token
    try:
        with urlopen(Request(url,headers=headers),timeout=timeout) as response:
            data=json.loads(response.read().decode("utf-8"))
        return data.get("status") in {"ahead","identical"}
    except (HTTPError,URLError,TimeoutError,ValueError):
        return False


def wait_for_agent_signal(path: Path, run_id: str, pass_number: int, timeout: int,
                          interval: float, process: subprocess.Popen[Any] | None,
                          playbook_repo: str) -> dict[str, Any]:
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if path.is_file():
            try:
                signal=json.loads(path.read_text(encoding="utf-8"))
                validate_signal_shape(signal,run_id,pass_number)
                if not verify_playbook_commit(playbook_repo,signal["playbook_commit"]):
                    raise ValueError("Central playbook commit is not verifiable on main.")
                return signal
            except (OSError,json.JSONDecodeError):
                pass
            except ValueError as exc:
                if "does not match the active audit" not in str(exc):raise
        if process is not None and process.poll() not in (None,0):
            raise RuntimeError("AI agent exited unsuccessfully (code {}).".format(process.returncode))
        time.sleep(max(0.2,interval))
    raise TimeoutError("No valid run-specific agent success signal arrived before timeout.")


def make_agent_task(run_id: str, pass_number: int, root: Path,
                    report: dict[str, Any], signal_path: Path) -> dict[str, Any]:
    return {"task_type":"targeted_ui_repair","run_id":run_id,"pass":pass_number,
        "repository_root":str(root),
        "sanitized_scope":"Repair verified UI audit findings while preserving working behavior.",
        "findings":actionable_findings(report),
        "required_context_updates":{"central_playbook":True,"central_operation_record":True,
            "target_ai_context":True,"fetch_back_central_commit":True},
        "success_signal":{"path":str(signal_path),"schema":"templates/UI-AUDIT-AGENT-SIGNAL.md",
            "must_match_run_id_and_pass":True},
        "constraints":["Do not persist or reproduce any incoming raw user message.",
            "Read current central and target instructions before editing.",
            "Make the smallest behavior-preserving correction; avoid unrelated rewrites.",
            "Update and fetch back central context before writing the success signal.",
            "Mark the worktree ready only after target changes and tests are complete.",
            "Do not claim visual verification without fresh browser screenshots."]}


def launch_and_wait(args: argparse.Namespace, run_id: str, pass_number: int,
                    root: Path, report: dict[str, Any], run_dir: Path) -> dict[str, Any]:
    signal_path=run_dir/"agent-signal.json"
    task_path=run_dir/"agent-task.json"
    signal_path.unlink(missing_ok=True)
    task_path.write_text(json.dumps(make_agent_task(run_id,pass_number,root,report,signal_path),
                                    indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    process=None
    if args.agent_command:
        command=shlex.split(args.agent_command)
        if not command:raise ValueError("Configured agent command is empty.")
        env=os.environ.copy()
        env.update({"UI_AUDIT_RUN_ID":run_id,"UI_AUDIT_PASS":str(pass_number),
            "UI_AUDIT_RUN_DIR":str(run_dir),"UI_AUDIT_AGENT_SIGNAL":str(signal_path),
            "UI_AUDIT_AGENT_TASK":str(task_path),"UI_AUDIT_REPO_ROOT":str(root)})
        # Agent output is intentionally not persisted; its task is sanitized.
        process=subprocess.Popen(command,cwd=str(root),env=env,stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    return wait_for_agent_signal(signal_path,run_id,pass_number,args.agent_timeout,
                                  args.poll_interval,process,args.playbook_repo)


def validate_required_themes(themes: list[str]) -> None:
    """Require both complete theme modes on every full audit run."""
    if set(themes) != {"light", "dark"}:
        raise ValueError("Both light and dark themes are required for every UI audit.")


def parse_args() -> argparse.Namespace:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url",required=True)
    parser.add_argument("--paths",nargs="+",default=["/","/privacy.html","/app.html"])
    parser.add_argument("--widths",nargs="+",type=int,default=[320,360,390,768,1024,1440])
    parser.add_argument("--themes",nargs="+",choices=["light","dark"],default=["light","dark"])
    parser.add_argument("--stage",choices=["before","after"],default="before",
                        help="Label screenshots and report for baseline or post-change verification.")
    parser.add_argument("--height",type=int,default=900)
    parser.add_argument("--output-dir",type=Path,default=Path("artifacts/ui-audit"))
    parser.add_argument("--full-page",action="store_true")
    parser.add_argument("--repair",action="store_true")
    parser.add_argument("--agent-command",help="Configured coding-agent launcher; receives run metadata via environment.")
    parser.add_argument("--wait-for-agent",action="store_true",help="Wait for an externally launched agent.")
    parser.add_argument("--agent-timeout",type=int,default=1800)
    parser.add_argument("--poll-interval",type=float,default=2.0)
    parser.add_argument("--max-passes",type=int,default=3)
    parser.add_argument("--playbook-repo",default="toptstudio/ToptStudio-Agent-Playbook")
    return parser.parse_args()


def main() -> int:
    args=parse_args()
    parsed=urlsplit(args.base_url)
    if parsed.scheme not in {"http","https"} or not parsed.netloc:
        print("ERROR: base URL must be absolute HTTP(S).",file=sys.stderr);return 2
    if not args.widths or any(w<240 or w>5000 for w in args.widths):
        print("ERROR: viewport widths must be between 240 and 5000 CSS px.",file=sys.stderr);return 2
    try:
        validate_required_themes(args.themes)
    except ValueError as exc:
        print("ERROR: {}".format(str(exc)),file=sys.stderr)
        return 2
    if args.max_passes<1 or args.max_passes>5:
        print("ERROR: max passes must be between 1 and 5.",file=sys.stderr);return 2
    repair=args.repair or bool(args.agent_command) or args.wait_for_agent
    if args.repair and not args.agent_command and not args.wait_for_agent:
        print("ERROR: repair mode requires --agent-command or --wait-for-agent.",file=sys.stderr);return 2

    run_id=uuid.uuid4().hex
    root=Path.cwd().resolve()
    run_dir=args.output_dir/run_id
    run_dir.mkdir(parents=True,exist_ok=True)
    print("UI audit run: {}".format(run_id))
    print("Artifacts: {}".format(run_dir))
    print("This runner accepts no raw message text and writes no prompt archive.")
    try:
        current=run_audit(args.base_url,args.paths,args.widths,args.themes,args.height,
                          run_dir/args.stage,args.stage,args.full_page)
        write_reports(current,run_dir/args.stage)
        baseline=current
        print("Baseline: {} errors, {} warnings, {} screenshots".format(
            current["error_count"],current["warning_count"],len(current["screenshots"])))
        if repair:
            for pass_number in range(1,args.max_passes+1):
                pending=actionable_findings(current)
                if not pending:break
                print("Waiting for verified agent pass {} ({} findings).".format(pass_number,len(pending)))
                signal=launch_and_wait(args,run_id,pass_number,root,current,run_dir)
                print("Accepted central context signal for pass {}.".format(pass_number))
                current=run_audit(args.base_url,args.paths,args.widths,args.themes,args.height,
                    run_dir/"after-pass-{}".format(pass_number),"after-pass-{}".format(pass_number),
                    args.full_page)
                write_reports(current,run_dir/"after-pass-{}".format(pass_number))
                (run_dir/"validated-signal-pass-{}.json".format(pass_number)).write_text(json.dumps({
                    "run_id":run_id,"pass":pass_number,"playbook_commit":signal["playbook_commit"],
                    "target_commit":signal.get("target_commit"),"status":"validated"},indent=2)+"\n",
                    encoding="utf-8")
                print("After pass {}: {} errors, {} warnings, {} screenshots".format(
                    pass_number,current["error_count"],current["warning_count"],len(current["screenshots"])))
        summary={"run_id":run_id,"repair_enabled":repair,"baseline":baseline,"final":current,
            "resolved_actionable_count":max(0,len(actionable_findings(baseline))-len(actionable_findings(current)))}
        (run_dir/"summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",
                                            encoding="utf-8")
        if current["error_count"]:return 1
        if repair and actionable_findings(current):return 1
        return 0
    except TimeoutError as exc:
        print("AGENT WAIT TIMEOUT: {}".format(safe_text(str(exc))),file=sys.stderr);return 3
    except Exception as exc:
        print("UI AUDIT FAILED: {}".format(safe_text(type(exc).__name__+": "+str(exc))),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
