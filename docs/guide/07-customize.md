# Make the board yours

This page changes the slots and their odds, the sounds, the effects on a slot, the bigger moments and the colors, and shows each change in the preview so you can judge it before you save.

## What you need

* Plinkathon running, with the dashboard open ([First run](02-first-run.md)).
* About half an hour for the whole page, and each section works on its own. Nothing here touches OBS, so do it before a stream or between streams.
* A short `.wav` or `.ogg` file, if you want your own sound. Any file will do for a try.

The **Widget** preview shows your look, text, animation and slot changes before you save them. A ball you drop with **Sub** always uses the saved board, so save first to see new odds at work.

## Slots and odds

Every slot says what one ball does to the time: **Mode** `multiply` makes the base time that many times longer or shorter, and `add seconds` adds or takes away a fixed number of seconds. The README's [The board](../../README.md#the-board) has the math and the default odds.

This is the **Board** tab with the default nine slots, before you change anything:

![The Board tab with the nine default slots, their chances and colors, the odds bar, the slot buttons and the line that gives the average result.](images/settings-board.png)

1. Open the **Board** tab. Below the slot list, open the dropdown that starts with **Load a preset** and pick **Even odds 7**.

   You should see the rows change to seven slots, the **Chance** column fill in, and a line under the table that starts `A tier 1 sub is worth` and gives the average, best and worst result. **Unsaved changes** appears at the bottom. A preset replaces every slot, including any sound, confetti or number color you chose for them.

2. In the first row, change **Label** to `Big`, **Value** to `6` and **Weight** to `0.5`.

   You should see the **Chance** of that row drop to about 8%, the other rows go up, and the best result in the line under the table become `6:00`, which is six times a base time of `1:00` (it is `9:00` if you kept the `1:30` from [First run](02-first-run.md)). The preview shows the new label as you type. **Weight** is a relative chance, so the numbers do not have to add up to 100. A result never goes below 0 seconds.

3. Press **Mirror left half**.

   You should see the last row become a copy of the first row, the second to last a copy of the second, and so on, so the board is the same on both sides. Here that makes two `Big` slots and the average goes up again.

4. Press **Add slot**.

   You should see one more row, a copy of the last slot. A board can have up to 17 slots. **Remove** at the end of a row takes that slot away, and a board keeps at least two. Press **Remove** on that new last row to go back to seven slots.

5. If your best slot should be a jackpot, check **Jackpot at**. It is the multiplier a drop has to reach to count as one.

   You should see the sentence under the table say about how often that happens, here `About 1 in 6 drops is a jackpot`. If no slot reaches it, the sentence reads `About 1 in never drops is a jackpot`, which means no jackpot is possible.

6. Press **Save changes**, then press **Sub** under **Try it**.

   You should see **Settings saved**, and the ball falls into the new board in the preview.

## Slot effects

Each slot can have its own sound, confetti and number color. They apply when a ball lands in that slot and never change a result.

1. On the **Board** tab, press **Show effects** at the end of a row.

   You should see a row open under it with **Landing sound**, **Confetti** and **Number color**, and the button now reads **Hide effects**.

2. Under **Landing sound**, click the field and pick a file. With no file, it says **Uses the landing sound from the Look tab**. The next section shows how to put a file there.

   You should see **Found in data/sounds** under the field once you pick a real file.

3. Pick **Always** under **Confetti** to throw confetti on every landing in this slot, or **Never** for none. **Auto (jackpots only)** is the default. Pick a color under **Number color** to change the number that pops out of the slot. Press **Use slot color** to go back to the slot's own color.

   You should see your choice stay in the row. **Reduce motion** turns confetti off everywhere, whatever you pick here.

4. Press **Save changes**.

   You should see **Settings saved**. A saved change also applies to balls that are already waiting to drop.

## Your own sounds

Out of the box the tick, landing and jackpot sounds are made by Plinkathon itself. You can swap each one for a file of your own.

1. Find your data folder. It is the one on the `data folder:` line in the Plinkathon window, and [First run](02-first-run.md#where-your-files-are) says how to find it. Inside it is a `sounds` folder, which Plinkathon makes if it is missing. Copy your `.wav` or `.ogg` file into it. Use a plain name such as `ding.wav`: letters, numbers, spaces, dots, dashes and underscores. A file can be up to 2 MB and 15 seconds long.

   You should see your file in the `sounds` folder.

2. In the dashboard, open the **Look** tab and click the **Landing sound** field.

   You should see your file name offered in a list. The list updates each time you click the field, so you do not need to reload the page.

3. Pick your file.

   You should see **Found in data/sounds** under the field. The **Peg tick sound** and **Jackpot sound** fields work the same way.

4. Press **Play sound** next to the field.

   You should see no error message, and you should hear your file at the volume you have set.

5. Set **Landing volume**. It is a share of **Sound volume**, so with both at 50 the file plays at a quarter of full volume. **Peg tick volume** and **Jackpot volume** do the same for the other two sounds. Then press **Save changes**.

   You should see **Settings saved**. From the next landing on stream, your file replaces the built-in chime, as long as the browser source's sound reaches OBS ([Put the board in OBS](03-obs.md) covers that).

If something looks wrong, the line under the field says what is happening:

| You see | What it means | What to do |
| :-- | :-- | :-- |
| **Not found in data/sounds, the built-in sound plays** | No file has that name in the `sounds` folder | Check the spelling and the folder, then click the field again |
| **Not a WAV or Ogg file, so the built-in sound plays. Export it again as .wav or .ogg.** | The file is named `.wav` or `.ogg` but is not one | Export it from your audio program again |
| **Use a plain file name ending in .wav or .ogg, like tick.wav** | The name you typed does not end in `.wav` or `.ogg`, has a character Plinkathon does not accept, or belongs to another kind of file, such as `.mp3` | Type the whole name with its ending, such as `ding.wav`. Export an `.mp3` or other file again as `.wav` or `.ogg`: renaming it is not enough. If the name has a character that is not accepted, rename the file |
| **Windows or Plinkathon can't use this file name, so the built-in sound plays. Rename the file, for example to tick.wav.** | The file is in the folder, but its name has a character Plinkathon does not accept, is longer than 64 characters or is a name *Windows* reserves, so the list leaves it out | Rename it to something short that starts with a letter or number and uses only the letters A to Z without accents, numbers, spaces, dots, dashes and underscores |

The README's [Sounds](../../README.md#sounds) section lists every limit and what happens when a file cannot play.

## Bigger moments

A big gift or a run of subs can get its own entrance and a banner before the ball falls.

1. Open the **Animations** tab and set **Subs for a big moment** to `10`. An event with at least that many subs counts as big, and a gift batch counts every sub in it. `0` turns big moments off, and it starts at `0`.

   You should see **Unsaved changes** appear.

2. Under **Big entrance**, pick an effect, for example **Drop**. Then press **Play big entrance**.

   You should see the preview play the big entrance, then a pause with a banner, as if a big gift had come in.

3. Open the **Text** tab and change **Incoming banner** to a line of your own. `{user}`, `{count}` and `{tier}` are filled in for you, and an empty line means no banner. Go back to the **Animations** tab and press **Play big entrance** again.

   You should see your words in the banner. The preview uses what you have typed, saved or not.

4. Press **Save changes**, then press **Gift bomb of 50** under **Try it**.

   You should see **Settings saved**, then the banner for the gift bomb, then one big ball.

**Reduce motion** on the same tab switches to plain fades. With it on there is no shake, zoom, ghost ball or confetti, your own keyframes do not play, and the results do not change. Leave it off for the next three sections.

## Ghost balls

A ghost ball is a faint ball that rolls every so often while the board is on screen with nothing falling, so the board never looks frozen. It has no name, no sound and no result.

1. Open the **Animations** tab. Turn off **Hide the widget when nothing is happening**, because with it on, which is the default, the board leaves before a ghost ball is due. Then turn on **Ghost balls**.

   You should see **Unsaved changes** appear.

2. Press **Save changes** and watch the preview without pressing anything.

   You should see **Settings saved**, and within about eight seconds a faint ball rolling down the board. The next one comes about eight seconds after that one lands. No row is added under **Recent results**. **Time between ghost balls (ms)** sets the wait.

3. If the board should still hide between events, turn **Hide the widget when nothing is happening** back on. Then set **Stay on screen after the last landing (ms)** to more than the time between ghost balls plus one fall plus a second, for example `13000` with the default times, and press **Save changes**.

   You should see **Settings saved**. After the next ball lands, one ghost ball rolls before the board leaves.

## Zoom on a jackpot

The board can zoom into the winning slot and back when a ball hits a jackpot. A jackpot is rare, so these steps make every ball one for a moment. Do this while you are not live, because a test ball sends real time to your outputs.

1. On the **Animations** tab, turn on **Zoom toward the slot on a jackpot**.

   You should see **Unsaved changes** appear.

2. Open the **Board** tab, write down the number in **Jackpot at**, and change it to `0.1`.

   You should see the sentence under the slot list end with `About 1 in 1 drops is a jackpot.`

3. Press **Save changes**, then press **Sub** under **Try it**.

   You should see the ball land, and the board zoom into that slot and back in about a second, with the jackpot banner over it.

4. Put your own number back in **Jackpot at** and press **Save changes**.

   You should see **Settings saved**, and the sentence under the slot list go back to what it said before.

## Your own entrance and exit

If none of the effects in the list is right, you can write your own as a short list of frames. The board moves from the first frame to the last.

1. On the **Animations** tab, set **Entrance** to **Custom keyframes**.

   You should see this under **Entrance keyframes**: `Entrance is set to Custom keyframes, so add keyframes here or pick another entrance.`

2. Paste this into **Entrance keyframes**. It makes the board fade in while it grows:

   ```json
   [{"opacity": 0, "transform": "scale(0.6)"}, {"opacity": 1, "transform": "scale(1)"}]
   ```

   You should see `Looks good. Press Play entrance to see it.` under the box.

3. Press **Play entrance** under the preview.

   You should see the board fade in and grow. **Entrance length (ms)** and **Entrance easing** still decide how long it takes and how it moves.

4. To see what a mistake looks like, delete the last `]`.

   You should see a line that starts with `Entrance keyframes aren't valid JSON` and names the place. The preview plays a plain fade until the text is right again. Put the `]` back.

5. For the exit, set **Exit** to **Custom keyframes**, paste this into **Exit keyframes**, and press **Play exit**:

   ```json
   [{"opacity": 1, "transform": "scale(1)"}, {"opacity": 0, "transform": "scale(0.6)"}]
   ```

   You should see `Looks good. Press Play exit to see it.` under the box, and the board fade out and shrink.

6. Press **Save changes**.

   You should see **Settings saved**.

**Big entrance** can be **Custom keyframes** too, and it uses the same **Entrance keyframes**. [Customizing](../customizing.md#custom-keyframes) lists everything a frame may hold and its limits.

## Colors and themes

1. Open the **Look** tab. Under **Start from a look**, press **Neon**.

   You should see the preview change at once, a message that says `Neon applied to the preview. Save to keep it.`, and `neon.css` in **Theme file**. The other looks are **Pachinko plum**, **Daylight** and **Midnight mono**.

2. Clear the **Theme file** field first, because the colors in a theme file win over the fields on this tab. Then change a few of the color fields below, for example **Pegs**, **Board backing** and **Slot label text**.

   You should see the preview change as you type or pick a color. Type `transparent` in **Board backing** for no backing at all. **Pachinko plum** and **Midnight mono** use no theme file, so with those there is nothing to clear.

3. To use a style file of your own, copy a `.css` file into the `themes` folder inside your data folder. The line under **Start from a look** names that folder. Then replace what is in the **Theme file** field with your file's full name, such as `mytheme.css`.

   You should see the preview take on what the file sets. It loads after the colors above, so it wins. The list under the field is read when the page opens, so a new file is offered there only after you reload the page. Press **Save changes** before you reload, or your unsaved changes are lost. [Customizing](../customizing.md#theme-files) lists the variables and class names a theme can change.

4. Press **Save changes**.

   You should see **Settings saved**.

If you try something and want the defaults back, press **Reset this tab**, next to **Import** and **Export** above the tab names. It asks `Reset Animations to defaults?` (with the name of the tab you are on), and **Reset** only changes the form. Nothing is saved until you press **Save changes**, and **Discard** puts the saved values back.

## What was checked

Checked on 2026-12-20, against version 0.2.0.

* Run: every dashboard step on this page, in a Chromium browser driven by a script, against a copy of Plinkathon on a spare port with a scratch data folder and a made-up sound and theme file. That includes the preview following unsaved slot, text and theme changes, the status lines under a sound field except the one about a file name *Windows* or Plinkathon can't use, the effects row, the big gift bomb and **Reset this tab**. **Play sound** was seen to start the file at the right level, and the page was not run on speakers. Ghost balls, the jackpot zoom and your own entrance and exit were run on 2026-12-21. The steps for removing the added slot, changing single colors and typing a theme file name were corrected after a review and walked again on 2026-12-21.
* Read but not run: the README for what happens to a sound that cannot play, the dashboard code for a preset clearing each slot's sound, confetti and number color, and the code for when a ghost ball is due and for the status line about a file name *Windows* or Plinkathon can't use.
* Not run: anything in OBS, so the sound on stream and the look of a theme in the OBS browser are not seen. The preview played no sound in the walk, so use **Play sound** to hear a file.
