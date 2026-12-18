Work in a browser, at https://creators.spotify.com, signed in to the church's Spotify
account. The church's show is: $show. If the account has more than one show, check the
one named at the top is the church's before you do anything.

If you are asked to sign in, stop and tell a person. Do not ask anyone to type a
password or a sign-in code into the chat.

Spotify is unlike the other places a sermon goes. There is no connection or program
that can upload an episode: the website is the only way in. And what you post here also
appears, some minutes later, in the show's feed, which is where the sermon's audio file
gets an address of its own.

## posting.post

What goes up is the church's choice: `$send`. With `audio`, upload the recording's
sound: if the recording is a video, upload its sound only, and never a made-up video of
a still picture. With `video`, upload the sermon's video when it has one, and the
recording otherwise.

What you will see, in order. Names of buttons change; the order has not.

1. **New episode** (on the show's home, or under Episodes). A page asks for a file.
   Choose it. The upload starts at once.
2. **Details.** Title and description: paste them exactly as given. **Episode art** or
   cover: upload the sermon's picture when it has one. Leave the season and episode
   numbers empty unless the church's notes say otherwise. Content: not explicit.
3. **Publish date.** Choose "now". The date listeners see is then today's; where the
   page lets you set the date, set it to the sermon's date.
4. **Review**, then **Publish**.

The episode's page opens, or it is at the top of Episodes. Its address is the `url`.
The episode's id is the last part of that address. Processing a video takes some
minutes; the page already exists.

Before step 1, open **Episodes** and look for this title. If it is there, do not upload
again: hand back that one.

**The feed.** The setting `also_feed` is `$also_feed`. When it is true: the show's feed
is `$feed`. After publishing, fetch the feed and find the item with this title. Hand back a second entry,
under the place `podcast`: `id` (the item's guid), `url` (the item's link), `audio` (the
address in its enclosure, beginning https://) and `at`. The feed can take up to an hour
to show a new episode. If it is not there after a few minutes, hand back the `spotify`
entry alone and say the feed had not caught up: the next sync from the feed adds it.

## Check

Open https://creators.spotify.com. You are in if you see the church's show named, its
episodes listed, and a **New episode** button. Change nothing.
