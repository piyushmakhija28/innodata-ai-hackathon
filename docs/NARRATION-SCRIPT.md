# Demo Video Narration Script — record your own voice over the 64s video

**How to use:** play `videos/innodata-demo.mp4`, read each block when its scene
appears (timings below), record with Win+G / OBS / phone mic, then send me the
audio file — I will sync it with the video and render the final cut.

---

## English version (professional, for judges)

**[0:00 — Title]**
Hi, I'm presenting our hackathon prototype: two complete, validated evaluation
pipelines built from scratch — a Coding Task Factory and a visual benchmark.

**[0:04 — Problem]**
Evaluating AI coding systems needs realistic feature-development tasks. But
hand-written tasks don't scale, they leak, and they rarely ship with a reference
implementation plus tests that both detect the missing feature and protect
existing behaviour. So we automated task creation itself.

**[0:09 — How it works]**
Each task starts as a small spec: an instruction, feature tests, and
anchor-based edits. The pipeline applies those edits to a pristine snapshot of
the repository — that diff *is* the reference implementation. And before any
task ships, a validation gate requires the reference to pass all tests, and the
pristine baseline to fail them. Broken specs are rejected automatically.

**[0:20 — Harbor conformance]**
Every emitted package conforms to the Harbor task interface — version zero
twenty-five point x: task config, instruction, container environment, reference
solution, and a verifier that writes the reward.

**[0:25 — Tasks]**
On the pinned Click eight-point-one-point-eight baseline, we generated five
feature tasks — utility functions, two new parameter types, and hidden
argument support.

**[0:30 — Harbor evidence]**
Here's the proof that matters: the official Harbor CLI, version 0.25.0, ran
every package end to end. The no-op agent scores zero — the tests catch the
gap. The oracle agent scores one — the reference implementation passes. Ten out
of ten trials.

**[0:35 — Deeper evidence]**
And it goes deeper: three subtly wrong implementations — all caught by the
verifier. The full upstream Click test suite — six hundred twenty-eight tests —
passes with our features applied. And regeneration is byte-for-byte
deterministic.

**[0:40 — Visual benchmark]**
Challenge two: chart understanding. Analyst agents read business dashboards,
and wrong readings cause wrong decisions. We generated sixty charts and two
hundred forty-nine questions across five visual capabilities — with ground
truth derived from the rendering data table *before* any model sees it.

**[0:47 — Fairness audit]**
And here's our key lesson. Our first evaluation said counting was the weakest
skill. But when we audited item margins, ten questions had values within two
percent of the threshold — visually ambiguous for anyone. After fixing the
thresholds and re-measuring, the gap mostly vanished. The real lesson: audit
item margins *before* claiming a model weakness.

**[0:54 — Results]**
Final results: ninety-eight percent for the newer model, ninety-six-point-four
for the older one — against a sixteen percent random-guess floor. And the one
finding that survives the audit: models flip trend direction on small changes.

**[0:59 — Close]**
Everything is open, seeded, pinned, and reproducible from the repository.
Thank you.

---

## Hinglish version (agar natural lagna chahte ho)

**[0:00]** Namaste! Humne is hackathon mein do complete, validated evaluation
pipelines banaye hain — ek Coding Task Factory, aur ek visual benchmark.

**[0:04]** AI coding systems ko evaluate karne ke liye realistic feature tasks
chahiye. Lekin haath se likhe tasks scale nahi karte, leak ho jate hain, aur
unmein reference implementation aur proper tests hote hi nahi. Toh humne task
banane ka process hi automate kar diya.

**[0:09]** Har task ek chhoti spec se start hota hai — instruction, feature
tests, aur anchor-based edits. Pipeline ye edits pristine snapshot pe apply
karta hai — aur wahi diff reference implementation hai. Aur task ship hone se
pehle ek validation gate hai: reference ko sab tests pass karne chahiye, aur
baseline ko fail karna chahiye. Broken specs automatically reject ho jate hain.

**[0:20]** Har package Harbor task interface follow karta hai — version 0.25.x:
task config, instruction, container environment, reference solution, aur
verifier jo reward likhta hai.

**[0:25]** Pinned Click 8.1.8 baseline pe humne paanch feature tasks banaye —
utility functions, do naye parameter types, aur hidden argument support.

**[0:30]** Sabse important proof: official Harbor CLI, version 0.25.0 ne har
package end-to-end chalaya. No-op agent zero laata hai — tests gap pakadte
hain. Oracle agent one laata hai — reference implementation pass hota hai.
Das mein se das trials pass.

**[0:35]** Aur iske aage: teen galat implementations try ki — teeno verifier ne
pakad li. Click ka poora test suite — 628 tests — hamare features ke saath
pass. Aur pipeline regenerate karne pe byte-for-byte same output aata hai.

**[0:40]** Challenge do: chart understanding. Analyst agents dashboards padhte
hain, aur galat reading se galat decision hota hai. Humne 60 charts aur 249
questions banaye, paanch visual capabilities pe — ground truth rendering data
table se aata hai, model ke dekhne se pehle.

**[0:47]** Aur hamara key lesson: pehle evaluation mein counting sabse weak
lagi. Lekin item margins audit kiye toh 10 questions mein values threshold ke
2% ke andar thi — kisi ke liye bhi ambiguous. Thresholds fix karke dobara napa,
toh gap zyada tar khatam ho gaya. Lesson ye hai: model weakness claim karne se
pehle item margins audit karo.

**[0:54]** Final results: naye model ne 98%, purane ne 96.4% — random guess 16%
hai. Aur jo finding audit ke baad bhi khadi hai: chhote changes pe models trend
direction ulta bol dete hain.

**[0:59]** Sab kuch open, seeded, pinned aur reproducible hai. Thank you!

---

## Recording tips

- Phone mic ya headset, shaant kamra, mic se ~15cm door
- Har block ke beech 1 second pause — main sync mein trim kar dunga
- Ek hi take perfect nahi chahiye: har block alag-alag record karo, merge main kar dunga
- Save as: `narration-en.m4a` / `narration-hi.m4a` (ya wav/mp3) aur mujhe file ka
  path bata do
