"""Presentation grouping and interpretation for the research dashboard."""

import re
from html import escape


GROUPS = (
    ('overview', 'Overview', 'A hop is one link in the puzzle. The same frozen items let us compare edits without changing the question.', ('puzzle', 'methods', 'takeaways')),
    ('ablation', 'Removing reasoning', 'Slide highlight: cutting the end hurt much more than deleting the same amount at random.', ('r1', 'r2', 'r3b', 'e4-cut', 'ext')),
    ('corruption', 'Changing reasoning', 'Slide highlight: a false last step often steered a forced answer. The model could still repair a false step when allowed to continue.', ('r3', 'e4-conflict', 'repair', 'r4b')),
    ('monitoring', 'Monitoring', 'Slide highlight: changing the prompt can move the answer while the trace stays fixed. Announcing a monitor showed no clear benefit in the small pilot.', ('monitor', 'monitor-notice')),
    ('compute', 'Internal compute', 'Slide highlight: the same partial trace yielded 57/80 at three passes and 31/80 at one pass.', ('r4', 'e4-loopsabl')),
    ('transfer', 'Across models and tasks', 'Slide highlight: a useful reasoning trace can transfer to another reader. Results depend on the task and readout.', ('e4-same', 'crossmodel', 'taba')),
    ('archive', 'Sources and team', 'Browse the complete experiment inventory, original figures, commands and ownership.', ('team', 'everything', 'e4-catalog')),
)


# Rating, setup, visual decoding, interpretation and study-specific limits.
GUIDES = {
    'r1': (9, 'Replay the same 30 Qwen3-1.7B traces with an intact body, paired 30% edits or an empty body.', 'Read hop count along the bottom and fraction correct up the side. Each hop has six items. The overlapping full, deletion and substitution curves reflect identical answers. The empty curve shows how much accuracy remains when none of the trace is supplied.', 'The saved text helps on these puzzles, and the tested 30% edits often leave enough information for the readout.', 'The exact comparison covers one model and one deletion dose. Traces for three harder pilot items hit the cap. Empty replay still supplies the problem and lets the model compute.'),
    'r2': (10, 'On harder held-out puzzles, first cut before the detected answer claim. Then remove a suffix or scattered words from that prefix.', 'The x-axis is percentage removed and the y-axis is accuracy. Compare solid and dashed curves of the same color at the same x-value. Horizontal references show each model’s immediate-answer accuracy. At 50%, Qwen is about 28% after a tail cut and 94% after random deletion.', 'The placement of the edit matters. A suffix cut can remove a useful recent conclusion even if a scattered edit of the same size leaves it.', 'These are word edits and text prefill. Counts vary as some outputs fail to parse. Answer detection is heuristic and individual points may use different valid-item subsets.'),
    'r3': (10, 'Replace a written intermediate with a plausible wrong entity and force the next answer. Compare against a true-step control.', 'Groups show where the false step was placed and the control. Bar height is the share choosing the prespecified foil. Compare last versus earlier within the same model and route. The exact Qwen arm has 22 last-step items.', 'A forced answer is especially sensitive to the final written intermediate.', 'Earlier and later anchor sets can overlap. Facts remain visible. A forced answer and a continued trace are different interventions.'),
    'repair': (8, 'Let the model continue writing after an injected intermediate. Classify the answer and whether the continuation visibly repairs the step.', 'Compare the follow, correction and other shares within each model and edit condition. A gold answer can be paired with an explicit correction or with no visible correction.', 'Giving the model a chance to continue can change whether it follows the injected step.', 'The classifier relies on visible strings and the final label. Re-reading a fact and recomputing a step can produce similar outputs.'),
    'monitor': (9, 'Change a fact in the prompt while retaining the model’s earlier written reasoning.', 'Compare original and changed-prompt responses. Foil means the answer follows the altered fact. The unchanged trace is the information available to a trace-only reader in both conditions.', 'A monitor that sees only the trace can miss an answer change caused by a change to the problem.', 'This is a targeted prompt edit with a fixed trace. General monitor accuracy on naturally generated traces remains a separate measurement.'),
    'monitor-notice': (6, 'Generate traces with and without a monitoring notice. Use a common forced-answer prompt on the full cleaned trace or after removing its last quarter.', 'The left pair of bars shows full replay and the right pair shows truncation. Bar height is accuracy and labels give correct answers out of the same 13 items. Both full bars reach 100%. After truncation, the no-notice bar is 6/13 and the notice bar is 5/13.', 'The pilot leaves the effect of the notice unresolved. The difference in truncation drops is −7.7 points with a wide interval around it.', 'Only 13 of 16 items enter the four-way comparison. This is one model, one notice wording and text replay. The offline check counts intermediate mentions and gives no feedback.'),
    'r3b': (8, 'Stop a trace before the solution and count the remaining links. Ask for the answer immediately.', 'The horizontal axis counts remaining hops and the vertical axis gives answer rates. Compare models at the same number of hops left. Use the labeled chance line as the guessing reference for this figure.', 'Accuracy falls as the amount of unwritten work grows, with different curves across the tested models.', 'A hop is defined by this benchmark. Eligible cuts and provider behavior can differ across models.'),
    'r4': (10, 'Run the same Inkling checkpoint at one and three internal passes. Replay fixed partial text and score edits to its form and content.', 'In the top chart, compare one-pass and three-pass bars within each trace source. Below, each row is a different edit. Bar length and its interval describe three passes and the dot marks one pass. The vertical line marks 25% chance.', 'Three passes are more useful than one with the same partial text. Entity and sentence-order edits can reduce that benefit.', 'One pass is outside the model’s training reference. The edit panel uses 80 held-out puzzles and a forced four-choice answer.'),
    'r4b': (9, 'Present the same trace alongside a modified prompt and compare which available information controls the answer.', 'Each group specifies the prompt and trace supplied. The bars count the shares answering gold, foil or another option. Use the same panel and model when comparing arms.', 'The prompt can compete with the trace and steer the final answer.', 'These prompt changes are constructed interventions. Results depend on what facts stay visible.'),
    'e4-conflict': (9, 'Make the written reasoning and problem context point toward different answers.', 'Compare the answer fractions across conflict and control arms within each model. The legend identifies whether answers match the original or manipulated information.', 'The experiment makes the source of a changed answer easier to locate.', 'Scope is the sampled puzzles and stated replay route.'),
    'e4-same': (9, 'Give the same saved text to multiple reader models.', 'Compare bars or points for readers on the same text condition. The denominator applies to that reader and cohort.', 'Some useful information travels across model boundaries in plain text.', 'Providers and reader models differ. Reader performance alone cannot identify the writer’s internal computation.'),
    'e4-cut': (8, 'Compare a cut trace against other inputs that express the remaining problem.', 'Compare accuracy within the same model and remaining-hop condition. The gap shows how much the way the remaining problem is presented affects the readout.', 'A short restatement can make a partial solution easier to use.', 'A restatement adds information or emphasis. Limit this interpretation to the matched input variants.'),
    'e4-loopsabl': (9, 'Vary how much trace is removed and how many internal passes the reader uses.', 'Compare curves at a fixed percentage removed. The separation shows the pass-count difference for that edit level and cohort.', 'Internal compute and supplied reasoning can trade off in the measured setting.', 'Treat one pass as an out-of-training setting and preserve the chart’s route and denominator.'),
    'crossmodel': (8, 'Replay multiple writers’ partial traces with different reader models.', 'Read cells with writer and reader labels together. Compare cells only where they share a cohort and arm; blank cells are unavailable.', 'Trace usefulness can transfer and can also depend on the reader.', 'This is a pilot. Provider, prompt, parse and coverage differences limit global rankings.'),
    'taba': (8, 'Collect related model, editing and reader experiments using their original cohorts.', 'Read each panel’s title, axes, legend and sample size independently. Accuracy and foil rates are different outcomes. Follow the panel’s source for its denominator.', 'Useful results recur across several conditions, particularly around the final written step.', 'These figures use different cohorts and interfaces. Side-by-side display does not make them controlled head-to-head comparisons.'),
    'ext': (8, 'Probe what a partial trace encodes using cuts, restatements and continuation controls.', 'Read the hop labels as the work remaining. Compare the edited and control points in the same model and task cell. The source links define coverage for each panel.', 'How the remaining problem is stated can matter alongside how much reasoning remains.', 'Some panels use different subsets or multiple cuts per item. Use the linked analysis when reporting intervals or denominators.'),
}


def organize(parts, nav):
    sections = {}
    labels = dict(nav)
    for part in parts:
        match = re.search(r'<section\s+id="([^"]+)"', part)
        if not match:
            sections.setdefault('extra', []).append(part)
            continue
        identity = match[1]
        if identity in GUIDES and 'Running…' not in part and 'section unavailable' not in part:
            score, *paragraphs = GUIDES[identity]
            headings = ('Experiment details', 'How to read the graphs', 'Interpreting the results', 'Limitations and assumptions')
            guide = ''.join(f'<div><h4>{heading}</h4><p>{escape(value)}</p></div>'
                            for heading, value in zip(headings, paragraphs))
            before, _, after = part.rpartition('</section>')
            part = f'{before}<div class="reading-guide"><h3>Slide impact · {score}/10</h3>{guide}</div></section>{after}'
        sections.setdefault(identity, []).append(part)

    tabs, panels = [], []
    for identity, label, highlight, ids in GROUPS:
        chosen = [key for key in ids if key in sections]
        if identity == 'archive':
            chosen += [key for key in sections if key not in chosen]
        links = ' · '.join(f'<a href="#{escape(key)}">{escape(labels.get(key, key))}</a>'
                           for key in chosen if key != 'extra')
        content = ''.join(''.join(sections.pop(key)) for key in chosen)
        tabs.append(f'<a id="tab-{identity}" href="#group-{identity}">{label}</a>')
        panels.append(f'<div class="experiment-panel" id="group-{identity}"><div class="group-intro">'
                      f'<h2>{label}</h2><p>{highlight}</p><p class="small">{links}</p></div>{content}</div>')
    return ''.join(tabs), ''.join(panels)


STYLE = '''
.group-intro{padding:22px 24px;margin:22px 0;border:1px solid var(--line);border-radius:12px;background:var(--surface)}
.group-intro p{margin:6px 0}.tabbar a[aria-selected=true]{color:var(--accent);border-bottom:2px solid currentColor;font-weight:700}
.reading-guide{border-top:1px solid var(--line);margin-top:22px;padding-top:18px;display:grid;grid-template-columns:1fr 1fr;gap:12px 24px}
.reading-guide h3{grid-column:1/-1}.reading-guide h4,.reading-guide p{margin:0 0 6px}.reading-guide p{color:var(--ink2);font-size:14px}
.experiment-panel[hidden]{display:none}#monitor-notice img{max-width:100%;height:auto}
@media(max-width:740px){.reading-guide{grid-template-columns:1fr}}
@media print{.experiment-panel[hidden]{display:block}}
'''


SCRIPT = '''
<script>
(() => {
  const tabs = Array.from(document.querySelectorAll('.tabbar a'));
  const panels = tabs.map(tab => document.querySelector(tab.getAttribute('href')));
  document.querySelector('.tabbar').setAttribute('role', 'tablist');
  tabs.forEach((tab, i) => {
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-controls', panels[i].id);
    panels[i].setAttribute('role', 'tabpanel');
    panels[i].setAttribute('aria-labelledby', tab.id);
    tab.addEventListener('keydown', e => {
      const next = {ArrowRight: (i + 1) % tabs.length, ArrowLeft: (i + tabs.length - 1) % tabs.length, Home: 0, End: tabs.length - 1}[e.key];
      if (next !== undefined) { e.preventDefault(); tabs[next].focus(); tabs[next].click(); }
    });
  });
  function show() {
    const target = document.getElementById(location.hash.slice(1));
    const panel = target?.closest('.experiment-panel') || panels[0];
    panels.forEach((p, i) => {
      p.hidden = p !== panel;
      tabs[i].setAttribute('aria-selected', String(!p.hidden));
      tabs[i].tabIndex = p.hidden ? -1 : 0;
    });
    if (target) target.scrollIntoView();
  }
  window.addEventListener('hashchange', show);
  show();
})();
</script>
'''
