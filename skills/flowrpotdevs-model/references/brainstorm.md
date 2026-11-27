# No reference image: brainstorm until the idea is stable

Every model starts from a reference image. When the person cannot give one, the skill builds the
reference with them, by asking questions, until they agree with a written concept card. The
concept card then stands in for the image in the plan stage. Nothing is planned or built from a
half-formed idea: a model planned from a guess is planned twice.

## How to ask

- Ask first for an image of any kind: concept art, a sketch, a phone photo of a drawing or a toy,
  a screenshot of something with the right feel. A rough picture beats a long description. Only
  when they have nothing, start the questions.
  - If they already said they have no picture, do not make them answer twice. In one message, say
    in a line that any rough picture would still help, then ask round 1.
  - The full image list in SKILL.md (front, side, back, close-up, both poses) is for people who
    have pictures. Without them, these rounds replace it.
- Three or four questions at a time, never a wall of them. The rounds below are a checklist, not
  a script: skip what the person already told you, and merge or reorder questions so each message
  asks the three or four that matter most next. For a vague idea ("a crystal turtle pet"), ask
  early about the feature that defines it (what the crystal shell looks like), offering shapes
  that suit flat-faced stud blocks. Offer concrete options to pick from,
  with an "or something else" at the end, because "what colour?" is harder to answer than "dark
  plum, ice blue or ember orange?".
- Repeat back what you heard in one line before the next round, so a misunderstanding shows early.
- Inspiration from real things is welcome ("a dragon crossed with a beetle", "the feel of a
  storm"). A specific character from another game or film is a starting point for questions, not
  something to copy: ask what they like about it and design from that.
- Stop asking when every line of the concept card below has an answer. Fill small gaps yourself
  and mark them "my suggestion" on the card, so the person can see and change them.

## The rounds

| Round | Ask about | Example options |
|---|---|---|
| 1. What it is | Creature, mount, pet, boss or prop; its job in the game; how rare it is; one word for its personality | A pet in a pen, a boss at the end of a zone, a legendary catch; cute, fierce, regal, goofy, eerie |
| 2. Body plan | Number of legs; wings or none; tail; neck long or short; head shape; what it is a mix of | Four legs and wings like a dragon; two legs like a bird; no legs, floating; a beetle's shell on a wolf's body |
| 3. Size and motion | Height in studs or what it stands next to; what moves and how (wings fold and open, jaw opens, tail sways) | 5 studs (as tall as a player), 15 studs (a big mount), 30 studs (a boss); wings that unfold on the reveal |
| 4. Colour | One main colour, one accent, one glow colour, and where the glow sits. Show two or three palettes as hex with names | Dark plum #3B2F55, plate #54447A, violet glow #8A4DFF; or ice blue, white, cyan glow |
| 5. Signature | The one feature that must read at phone size; anything they never want on it | Big horns, a glowing chest core, huge eyes, a tail blade; "no wings", "not cute" |

The stud look is fixed by this skill, so do not ask about the surface: every flat face gets molded
studs in its own colour, and glow, eyes, sockets, claws and fangs stay smooth.

## The concept card

Write it in the chat, short, and ask: "Does this match what you have in mind? Tell me what to
change, or say yes and I will plan it." Change it and show it again until they say yes. That yes
means the idea is stable. It is not yet the approval to build: the plan still needs its own yes.

```
Concept card: <name>
- What: <creature/prop>, <its job in the game>, <rarity>, <personality word>
- Body as blocks: <torso, neck, head, legs, tail, wings, with rough proportions>
- Size: <height> studs (stands next to <thing>)
- Moves: <what folds, opens or sways; the reveal>
- Palette: main <name #hex>, accent <name #hex>, glow <name #hex> on <where>
- Signature: <the one feature that reads at phone size>
- Leave out: <what they do not want; details too small for phone size>
- My suggestions: <anything you filled in yourself>
```

## From the card to the plan

- In `plan.json`, list the card as the reference:
  `{"name": "concept card (no image)", "shows": "<one line>", "takes": "everything: body plan, size, palette, motion"}`.
- Use the card's hexes as the palette, with the role of each colour. Take the proportions from
  the body line. `palette` and `grid` need an image, so they are skipped.
- Add a note saying the plan comes from a brainstorm, not an image. The hero shot and the board
  are then the first picture of the model anyone has seen, so ask the person to look at them
  closely: this is where "that is not what I meant" should come out, before any build.
