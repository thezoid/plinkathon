# Connect Twitch

Plinkathon can listen to your Twitch channel itself, so every sub, resub and gift drops a ball with no bot in between. You register a small Twitch app of your own once, paste its Client ID into the dashboard, and approve a short code on Twitch.

## What you need

* A Twitch account that owns the channel you stream on. Sign in as the channel owner, not as a moderator or an editor.
* Two-factor authentication turned on for that Twitch account. Twitch asks for it before it lets you register an app.
* About five minutes.

Plinkathon ships no Twitch app and no Client ID. Each streamer registers their own, so nothing about your connection is shared with anyone else's.

## Register your Twitch app

1. Open the Twitch developer console applications page at https://dev.twitch.tv/console/apps and sign in. You should see the page open at that address, asking you to sign in if you are not signed in yet.
2. Open the *Applications* tab and press *Register Your Application*. You should see a form for the new application's details.
3. Fill in *Name*. No other app on Twitch may have the same name, so use something like Plinkathon plus your channel name. You should see your name in the form.
4. Under *OAuth Redirect URLs*, type `http://localhost:3000` and press *Add*. Twitch requires one address here even though Plinkathon never uses it. You should see `http://localhost:3000` entered as the redirect address.
5. Under *Category*, pick the one that fits best. You should see your pick in the form.
6. Set the client type to Public. Plinkathon uses no client secret, so the app must not be Confidential. You should see the client type set to Public.
7. Tick *I'm not a robot* and press *Create*. You should see your new application on the *Applications* tab, under *Developer Applications*.
8. Press *Manage* next to your new application and copy the *Client ID*. You should see a string of letters and digits, which is your Client ID, and you have copied it.

The Client ID is a string of letters and digits. It is not a secret, so you can paste it into a chat or a settings export without harm. Do not create or copy a client secret: Plinkathon never asks for one.

## Connect Plinkathon

1. Open the dashboard and go to the **Twitch** tab. You should see a card named **Twitch connection** at the top of the tab, and under it the state **Not set up**.
2. Paste the Client ID into the **Client ID** field and press **Save changes**. The card at the top of the tab changes from **Not set up** to **Not connected**. You should see **Settings saved** for a moment, and then **Not connected** on the card.
3. Press **Connect Twitch**. The card shows a code and a link to the Twitch approval page. You should see the code under **Your code**, the link **Open the Twitch approval page**, and the state **Waiting for you to approve it on Twitch**.
4. Open the Twitch approval page from the card. Sign in as the channel owner if Twitch asks. You should see a page on Twitch's own site.
5. Check that the code Twitch shows is the same as the code on the card. You should see the same code in both places.
6. Approve it. Twitch shows what Plinkathon is asking for, which is only to view your subscriptions. You should see Twitch show that one request only, and then the dashboard change as described next.

Within a few seconds the card says **Connected** and the Twitch pill in the top bar reads **Twitch connected**. From now on a sub, resub or gift on your channel drops a ball. Your first real sub, resub or gift is the proof that it works end to end. To see a ball before that, press **Sub** under **Try it**, which tests the board but does not go through Twitch. The [README](../../README.md#twitch-without-a-bot) says how Plinkathon counts each kind.

## Only approve a code Plinkathon showed you

Approve only the code that your own dashboard just showed you. If a stranger sends you a Twitch activation code, or a page asks you to enter one you did not request, do not approve it: approving gives whoever started that login permission to see the subscriptions on your channel. Plinkathon also checks that the login belongs to your Client ID and to the one permission it asks for, and throws away anything else.

## What it can see

* Plinkathon asks for one permission, `channel:read:subscriptions`. It cannot post in chat, change your channel, read your email or see your password.
* The login stays on this PC, in a file called `tokens.json` in the Plinkathon data folder (the folder is printed when Plinkathon starts, and the README lists it under Your data). It is plain text, protected the same way as `settings.json` by your user profile's folder permissions. Do not share it.
* The login is never part of a settings export, never sent to the overlay, and never written to the log.
* **Disconnect Twitch** deletes `tokens.json` and asks Twitch to forget the login. You should see `Twitch disconnected. The saved login is deleted from this PC.` Changing the **Client ID** also deletes `tokens.json`, because a login only works with the app that issued it, but it does not tell Twitch. To have Twitch forget the login too, press **Disconnect Twitch** before you change it.

## If something goes wrong

The card at the top of the **Twitch** tab names the state. Here is what each one means.

| The card says | What it means | What to do |
| :-- | :-- | :-- |
| **Not set up** | No Client ID is saved | Follow this guide, paste the Client ID and press **Save changes** |
| **Couldn't check Twitch** | The dashboard could not read the status from Plinkathon | Make sure the Plinkathon window is still open, then press **Check again** |
| **Needs login** | Twitch no longer accepts the saved login. This also happens after you change the Client ID, or if you removed Plinkathon in your Twitch connections | Press **Connect Twitch** and approve a new code. New subs are not reaching the board until you do |
| **Can't reach Twitch** | Plinkathon can't get a connection to Twitch right now and keeps trying by itself | Check your internet connection. If it lasts, press **Disconnect Twitch** and connect again |
| **The code expired** | You did not approve the code in time | Press **Connect Twitch** to get a new one |
| **Login not finished** | The login was declined or stopped before it finished | Press **Connect Twitch** to try again |

Some other things you may see:

* After you cancel on the Twitch approval page, Twitch may send the tab to `localhost:3000`, and the browser says the page can't be reached. That is expected and harmless: nothing is listening there, and nothing was saved.
* If the card says **Needs login** soon after you connect, or says **Connected** and no subs ever arrive, you may have approved the code while signed in as an account that is not the channel owner. If the card says **Connected**, press **Disconnect Twitch** first. Then press **Connect Twitch** and sign in as the owner.
* If Twitch drops the connection, the card may show a note that subs in that time may be missing. Twitch does not send them again, so check your Twitch activity feed and add any that are missing with **Try it**.
* Twitch sends nothing when a sub renews on its own, so a silent renewal drops no ball. Only a resub the viewer shares in chat does.

## What was checked

Checked on 2026-12-20.

* Run: the dashboard side up to the first press of the connect button. A made-up Client ID in the **Client ID** field, the save, and the card changing from **Not set up** to **Not connected**, in a script-driven browser against a scratch copy of Plinkathon. Plinkathon's own connection code was tested against stand-in Twitch servers.
* Read but not run: the Twitch console steps, in Twitch's published documentation, compared with its page on registering an app again on 2026-12-21. That page does not mention the client type, so the words in step 6 are the least certain.
* Not run: the Twitch console and approval page, and **Connect Twitch** against live Twitch. A label or button there may be named a little differently on your screen. If one is, tell the maintainer in an issue so this page can be corrected.
