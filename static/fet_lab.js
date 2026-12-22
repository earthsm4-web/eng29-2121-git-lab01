(function () {
  function $(id) { return document.getElementById(id); }

  var VALID = {
    jfet_n: ["fixed", "self", "divider"],
    dmos_n: ["fixed", "self", "divider"],
    emos_n: ["fixed", "divider", "feedback"]
  };

  function fieldNames() {
    return ["vdd", "rd", "rs", "r1", "r2", "rg", "vg_bias", "idss", "vp", "vt", "k"];
  }

  function visibleFields(device, method) {
    var common = ["vdd", "rd", "rs"];
    var shockley = (device === "jfet_n" || device === "dmos_n");
    var specific = [];
    if (method === "fixed") specific = ["vg_bias"];
    if (method === "self") specific = [];
    if (method === "divider") specific = ["r1", "r2"];
    if (method === "feedback") specific = ["rg"];
    var model = shockley ? ["idss", "vp"] : ["vt", "k"];
    return common.concat(specific).concat(model);
  }

  function syncMethodOptions() {
    var devEl = $("device");
    var methEl = $("method");
    if (!devEl || !methEl) return;
    var allowed = VALID[devEl.value] || ["fixed", "self", "divider", "feedback"];
    Array.prototype.forEach.call(methEl.options, function (opt) {
      var ok = allowed.indexOf(opt.value) >= 0;
      opt.hidden = !ok;
      opt.disabled = !ok;
    });
    if (allowed.indexOf(methEl.value) < 0) {
      methEl.value = allowed[0];
    }
  }

  function updateFields() {
    syncMethodOptions();
    var devEl = $("device");
    var methEl = $("method");
    if (!devEl || !methEl) return;
    var device = devEl.value;
    var method = methEl.value;
    var show = visibleFields(device, method);
    fieldNames().forEach(function (name) {
      var el = document.querySelector('.fet-form [data-field="' + name + '"]');
      if (!el) return;
      el.style.display = show.indexOf(name) >= 0 ? "grid" : "none";
    });
    updateSchematic();
  }

  function onCaseChange() {
    var sel = $("case-select");
    if (!sel) return;
    var opt = sel.options[sel.selectedIndex];
    if (!opt || !opt.value) return;
    var dev = opt.getAttribute("data-device");
    var meth = opt.getAttribute("data-method");
    if (dev && $("device")) $("device").value = dev;
    syncMethodOptions();
    if (meth && $("method")) $("method").value = meth;
    updateFields();
  }

  function setText(id, text) {
    var el = $(id);
    if (el) el.textContent = text || "";
  }
  function val(id) {
    var el = $(id);
    return el ? (el.value || "").trim() : "";
  }

  function updateSchematic() {
    var dev = $("device") ? $("device").value : "jfet_n";
    var method = $("method") ? $("method").value : "self";

    ["jfet_n", "dmos_n", "emos_n"].forEach(function (d) {
      var g = $("sym-" + d);
      if (g) g.style.display = (d === dev) ? "" : "none";
    });
    ["fixed", "self", "divider", "feedback"].forEach(function (m) {
      var g = $("topo-" + m);
      if (g) g.style.display = (m === method) ? "" : "none";
    });

    setText("sch-rd", val("rd") ? "RD=" + val("rd") + " kOhm" : "");
    setText("sch-rs", val("rs") ? "RS=" + val("rs") + " kOhm" : "");
    setText("sch-r1", val("r1") ? val("r1") + " kOhm" : "");
    setText("sch-r2", val("r2") ? val("r2") + " kOhm" : "");
    setText("sch-rg", val("rg") ? val("rg") + " kOhm" : "");
    setText("sch-vg", val("vg_bias") ? "VG=" + val("vg_bias") + " V" : "");

    // show computed Q-point annotation only when current server result matches current selection
    var resultDataEl = $("fet-result-data");
    var rd = null;
    try { rd = resultDataEl ? JSON.parse(resultDataEl.textContent) : null; } catch (e) { rd = null; }
    if (rd && rd.hasResult && rd.device === dev && rd.method === method) {
      setText("sch-q", "Q-point");
      setText("sch-vgs", "VGSQ=" + Number(rd.vgsq).toFixed(4) + " V");
      setText("sch-id", "IDQ=" + Number(rd.idq_ma).toFixed(4) + " mA");
      setText("sch-vds", "VDSQ=" + Number(rd.vdsq).toFixed(4) + " V");
    } else {
      setText("sch-q", "");
      setText("sch-vgs", "");
      setText("sch-id", "");
      setText("sch-vds", "");
    }
  }

  function svgEl(name, attrs) {
    var el = document.createElementNS("http://www.w3.org/2000/svg", name);
    Object.keys(attrs || {}).forEach(function (k) { el.setAttribute(k, attrs[k]); });
    return el;
  }

  function renderGraph(containerId, graph, series) {
    var container = $(containerId);
    if (!container || !graph) return;
    var w = 520, h = 340, m = {l: 58, r: 20, t: 18, b: 44};
    var iw = w - m.l - m.r, ih = h - m.t - m.b;

    var pts = [];
    series.forEach(function (s) { (s.points || []).forEach(function (p) { pts.push(p); }); });
    if (graph.q_point) pts.push(graph.q_point);
    if (pts.length === 0) { container.textContent = "No graph data"; return; }

    var xMin = Math.min.apply(null, pts.map(function (p) { return p.x; }));
    var xMax = Math.max.apply(null, pts.map(function (p) { return p.x; }));
    var yMin = 0;
    var yMax = Math.max.apply(null, pts.map(function (p) { return p.y; }));
    if (xMax === xMin) xMax = xMin + 1;
    if (yMax === yMin) yMax = yMin + 1;
    var xPad = (xMax - xMin) * 0.08 || 1;
    var yPad = (yMax - yMin) * 0.12 || 1;
    xMin -= xPad; xMax += xPad; yMax += yPad;

    function sx(x) { return m.l + ((x - xMin) / (xMax - xMin)) * iw; }
    function sy(y) { return m.t + ih - ((y - yMin) / (yMax - yMin)) * ih; }

    var svg = svgEl("svg", {viewBox: "0 0 " + w + " " + h, class: "fet-svg"});
    svg.appendChild(svgEl("rect", {x:0,y:0,width:w,height:h,fill:"#fbfdff"}));

    for (var i = 0; i <= 5; i++) {
      var xv = xMin + (i/5)*(xMax-xMin);
      var x = sx(xv);
      svg.appendChild(svgEl("line",{x1:x,y1:m.t,x2:x,y2:m.t+ih,stroke:"#e6edf3","stroke-width":"1"}));
      var tx = svgEl("text",{x:x,y:h-8,"text-anchor":"middle","font-size":"11",fill:"#5b6775"});
      tx.textContent = xv.toFixed(2);
      svg.appendChild(tx);

      var yv = yMin + (i/5)*(yMax-yMin);
      var y = sy(yv);
      svg.appendChild(svgEl("line",{x1:m.l,y1:y,x2:m.l+iw,y2:y,stroke:"#e6edf3","stroke-width":"1"}));
      var ty = svgEl("text",{x:m.l-8,y:y+4,"text-anchor":"end","font-size":"11",fill:"#5b6775"});
      ty.textContent = yv.toFixed(2);
      svg.appendChild(ty);
    }

    svg.appendChild(svgEl("line",{x1:m.l,y1:m.t+ih,x2:m.l+iw,y2:m.t+ih,stroke:"#334155","stroke-width":"1.2"}));
    svg.appendChild(svgEl("line",{x1:m.l,y1:m.t,x2:m.l,y2:m.t+ih,stroke:"#334155","stroke-width":"1.2"}));
    var xl = svgEl("text",{x:m.l+iw/2,y:h-2,"text-anchor":"middle","font-size":"12",fill:"#1f2937"});
    xl.textContent = graph.x_label || "X"; svg.appendChild(xl);
    var yl = svgEl("text",{x:14,y:m.t+ih/2,"text-anchor":"middle","font-size":"12",fill:"#1f2937",transform:"rotate(-90 14 "+(m.t+ih/2)+")"});
    yl.textContent = graph.y_label || "Y"; svg.appendChild(yl);

    if (xMin < 0 && xMax > 0) {
      svg.appendChild(svgEl("line",{x1:sx(0),y1:m.t,x2:sx(0),y2:m.t+ih,stroke:"#94a3b8","stroke-width":"1","stroke-dasharray":"4 3"}));
    }

    series.forEach(function (s) {
      var pts2 = (s.points||[]).filter(function(p){return isFinite(p.x)&&isFinite(p.y);});
      if (pts2.length === 0) return;
      var d = pts2.map(function(p,i){ return (i===0?"M":"L") + sx(p.x).toFixed(2) + " " + sy(p.y).toFixed(2); }).join(" ");
      svg.appendChild(svgEl("path",{d:d,fill:"none",stroke:s.color,"stroke-width":s.width||"2","stroke-dasharray":s.dash||""}));
    });

    if (graph.q_point && isFinite(graph.q_point.x) && isFinite(graph.q_point.y)) {
      var q = graph.q_point;
      svg.appendChild(svgEl("circle",{cx:sx(q.x),cy:sy(q.y),r:"4.5",fill:"#dc2626",stroke:"#fff","stroke-width":"1.5"}));
      var ql = svgEl("text",{x:sx(q.x)+8,y:sy(q.y)-8,"font-size":"11",fill:"#b91c1c"});
      ql.textContent = "Q"; svg.appendChild(ql);
    } else {
      var nq = svgEl("text",{x:m.l+10,y:m.t+ih-10,"font-size":"12",fill:"#b45309"});
      nq.textContent = "No valid Q-point (region not passing)";
      svg.appendChild(nq);
    }

    var ly = m.t + 10;
    series.forEach(function (s, idx) {
      var y = ly + idx*16;
      svg.appendChild(svgEl("line",{x1:m.l+10,y1:y,x2:m.l+28,y2:y,stroke:s.color,"stroke-width":"2","stroke-dasharray":s.dash||""}));
      var t = svgEl("text",{x:m.l+32,y:y+4,"font-size":"11",fill:"#334155"});
      t.textContent = s.label; svg.appendChild(t);
    });
    if (graph.q_point) {
      var yq = ly + series.length*16;
      svg.appendChild(svgEl("circle",{cx:m.l+19,cy:yq,r:"3.5",fill:"#dc2626"}));
      var tq = svgEl("text",{x:m.l+32,y:yq+4,"font-size":"11",fill:"#334155"});
      tq.textContent = "Q-point"; svg.appendChild(tq);
    }

    container.innerHTML = "";
    container.appendChild(svg);
  }

  function renderGraphs() {
    var dataEl = $("fet-graph-data");
    if (!dataEl) return;
    var data;
    try { data = JSON.parse(dataEl.textContent); } catch (e) { return; }
    if (!data) return;
    var a = data.graph_a;
    var b = data.graph_b;
    if (a) {
      renderGraph("graph-a", a, [
        {label:"Transfer curve", color:"#2563eb", points:a.transfer_curve || []},
        {label:"Bias line", color:"#16a34a", points:a.bias_line || [], dash:"5 4"}
      ]);
    }
    if (b) {
      renderGraph("graph-b", b, [
        {label:"DC load line", color:"#7c3aed", points:b.load_line || []}
      ]);
    }
  }

  function scheduleSubmit() {
    var form = $("fet-form");
    if (!form) return;
    clearTimeout(scheduleSubmit._t);
    scheduleSubmit._t = setTimeout(function () {
      if (form.requestSubmit) form.requestSubmit();
      else form.submit();
    }, 500);
  }

  document.addEventListener("DOMContentLoaded", function () {
    var caseSel = $("case-select");
    var devSel = $("device");
    var methSel = $("method");
    if (caseSel) caseSel.addEventListener("change", function () { onCaseChange(); scheduleSubmit(); });
    if (devSel) devSel.addEventListener("change", function () { updateFields(); scheduleSubmit(); });
    if (methSel) methSel.addEventListener("change", function () { updateFields(); scheduleSubmit(); });

    // Update schematic labels live; auto-submit after debounce so result updates immediately.
    fieldNames().forEach(function (name) {
      var input = $(name);
      if (!input) return;
      input.addEventListener("input", function () { updateSchematic(); scheduleSubmit(); });
      input.addEventListener("change", function () { updateSchematic(); scheduleSubmit(); });
    });

    updateFields();
    renderGraphs();
  });
})();
