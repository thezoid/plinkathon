// SPDX-License-Identifier: AGPL-3.0-or-later
// Paste this whole file into one Execute C# Code step of a Streamer.bot action with the four Kick subscription triggers.
// It was compiled against stand-in classes but not run in Streamer.bot, and no live Kick event was run.
using System;
using System.Net.Http;
using System.Text;
using Newtonsoft.Json;

public class CPHInline
{
    // Leave empty for Plinkathon on this PC. Paste the API token here only if "Trust this PC" is off.
    private static readonly string token = "";
    // 8777 is the default port. Change it here if you run Plinkathon on another port, or on another PC (then the token is needed).
    private static readonly string url = "http://127.0.0.1:8777/api/events";
    private static readonly HttpClient client = new HttpClient { Timeout = TimeSpan.FromSeconds(10) };

    public bool Execute()
    {
        string type;
        int count = 1;
        switch (CPH.GetEventType())
        {
            case EventType.KickSubscription: type = "sub"; break;
            case EventType.KickResubscription: type = "resub"; break;
            case EventType.KickGiftSubscription: type = "gift"; break;
            case EventType.KickMassGiftSubscription:
                type = "gift";
                if (!CPH.TryGetArg("count", out count) || count < 1) count = CountRecipients();
                break;
            default:
                CPH.LogWarn("Plinkathon: this action only handles the four Kick subscription triggers");
                return false;
        }
        count = Math.Min(count, 10000);

        CPH.TryGetArg("user", out string user);
        CPH.TryGetArg("isAnonymous", out bool isAnonymous);
        if (isAnonymous || string.IsNullOrWhiteSpace(user)) user = "anonymous";

        string json = JsonConvert.SerializeObject(new { type, user, count, source = "kick" });
        try
        {
            using (var request = new HttpRequestMessage(HttpMethod.Post, url) { Content = new StringContent(json, Encoding.UTF8, "application/json") })
            {
                request.Headers.ExpectContinue = false;
                if (token != "") request.Headers.TryAddWithoutValidation("Authorization", "Bearer " + token);
                using (HttpResponseMessage response = client.SendAsync(request).GetAwaiter().GetResult())
                {
                    int status = (int)response.StatusCode;
                    if (!response.IsSuccessStatusCode)
                    {
                        CPH.LogError("Plinkathon: " + type + " x" + count + " was refused with status " + status + " and did not count");
                        return false;
                    }
                    string body = response.Content.ReadAsStringAsync().GetAwaiter().GetResult();
                    CPH.LogInfo("Plinkathon: " + type + " x" + count + " from " + user + " -> " + status + " " + body);
                    return true;
                }
            }
        }
        catch (Exception error)
        {
            CPH.LogError("Plinkathon: could not reach " + url + ": " + error.Message);
            return false;
        }
    }

    private int CountRecipients()
    {
        int found = 0;
        while (CPH.TryGetArg("recipient." + found + ".userName", out string name)) found++;
        return Math.Max(found, 1);
    }
}
