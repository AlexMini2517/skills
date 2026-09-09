---
name: bisection-debugging
description: Find the exact component, element, or line causing a hard-to-pin-down bug by disabling half the suspects at a time and checking the result, narrowing the search space each round. Use whenever the cause is unclear across multiple files or components, a first fix attempt didn't work and the bug still gets reported, the user asks "why does X happen" without knowing where, or you cannot directly observe the failure yourself and depend on the user checking a real device, browser, or environment and reporting back. Especially useful for UI layout/overflow bugs, but applies to any bug with several plausible suspects and a pass/fail check.
---

# Bisection debugging

This is binary search applied to a bug instead of a sorted array. When the cause could be any of several components and you can't observe the failure directly, guessing burns round trips. Cutting the suspect list in half each time gets you to the exact line in a bounded number of steps, and gives the user a paper trail of what's already been ruled out instead of a pile of speculative fixes.

Reach for it when direct diagnosis stalls, not on the first attempt. If you have a strong, specific hypothesis, try that fix first. Bisect once that guess fails or once there's no strong hypothesis to begin with.

## The loop

Each round:

1. **Pick the midpoint.** Choose one component, element, or code path that's still a suspect, roughly splitting the remaining search space in half.
2. **Disable it, don't delete it.** Swap its real content for an inert, clearly labeled placeholder, keeping the same outer layout/structure so you're removing content, not removing the thing that might itself be causing the bug:

   ```tsx
   {/* TEST STEP 4: is AppScreenBar the source of the overflow? */}
   <div className="rounded-xl border border-dashed p-4 text-center text-xs text-muted-foreground">
     [TEST: AppScreenBar disabled]
   </div>
   ```

3. **Ask one closed question, both branches stated up front:**

   > Reload and check: is the right edge still cut off?
   > - If yes → the cause is not in AppScreenBar, next we disable the exercise list instead.
   > - If no → the cause is inside AppScreenBar, next we narrow inside it.

   State both branches before the user answers. A one-word reply is then enough to act on immediately, no follow-up question needed.
4. **Act on the answer.** Re-enable whatever the answer cleared, disable the next midpoint inside whatever's left, and repeat.

## Content vs structure

Sometimes the suspect region is a structural wrapper, but the real trigger is what's inside it (a long string forcing a flex child to expand, for instance). Don't just disable the whole thing. Swap the real content for a short, fixed stand-in while leaving the markup and classes untouched:

```tsx
<span className="min-w-0 flex-1 truncate font-semibold">Short Name</span>
```

Fixed with a short string, broken with the real one → the content is the trigger, not the structure. That's a different fix than "this element is wrong."

## Keep the trail

Number every placeholder sequentially (`TEST STEP 1`, `TEST STEP 2`, ...), across files if the search moves between them. Never restart the numbering and never drop a step. This is the bisection log: whoever reads it next, including you on a later turn, can see exactly which branches are already ruled out instead of re-deriving them from scratch.

## Landing the fix

Once one answer flips (broken without X, fixed with X), that's the exact element. Fix it there, not in the placeholder.

Then check for siblings. The same broken pattern often shows up in more than one place, because near-identical components get built from the same template. A negative-margin bug in one header component usually means the sibling header component elsewhere in the app has it too. Search for the pattern and fix every instance you find, not just the one that happened to be in the bisection path.

## Close the loop

- Re-enable every disabled component, outermost first, and re-verify after each restoration. A fix that only works with the siblings still stubbed out isn't verified.
- Remove every placeholder and `TEST STEP` comment before finishing. Debug scaffolding doesn't ship.
- Run whatever validation exists (typecheck, build, tests) as the last step, before considering the bug closed.

## Guardrails

- Stay inside the files the current branch actually implicates. Wandering into unrelated files "while you're in there" burns trust and muddies the log, even when the wandering is well-intentioned.
- If you can check a hypothesis yourself against something you already have (a screenshot, a log, a saved file), do that before spending another round trip asking the user to confirm something you could verify directly.
- Keep the check question closed (yes/no, still broken/fixed) rather than open ("what do you see now?"). Open questions turn a bisection into a conversation and slow the loop down.
