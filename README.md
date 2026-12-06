# Tamil Brahmin calendar

Free calendar feeds for Tamil Brahmin (Smartha) tharpanam days, festivals and monthly vratams. Subscribe once in Apple Calendar or Google Calendar and the dates keep updating on their own.

## What's included

| Calendar | What's in it |
|---|---|
| Tharpanam | Every Amavasai (Thai, Aadi and Mahalaya marked), masa pirappu (sankramanam) tharpanam, all Mahalaya Paksham days, and grahanam visible from Chennai |
| Festivals | Pongal, Puthandu, Avani Avittam, Gayatri Japam, Varalakshmi Vratam, Vinayagar Chathurthi, Navaratri, Deepavali, Karthigai Deepam, Vaikunta Ekadasi and more |
| Monthly vratams | Ekadasi (Smartha dates), Pradosham, Sankatahara Chaturthi, Sashti, Pournami |
| Daily Tamil calendar | Every day shows the Tamil date and star (nakshatram), e.g. "⭐ Swathi → Visakam · Karthigai 20". Notes give the Tamil year, star and tithi end times, and sunrise/sunset. No alerts. |
| Any mix | Tick what you want and add it as separate calendars (switch each on/off later) or as one combined calendar |

Each event shows the Tamil date and the tithi, star or transit times in IST. Every tharpanam, festival and vratam has two alerts: 6 PM the evening before and 6 AM on the day. The daily Tamil calendar has none.

## How to subscribe

Open https://samimvs.github.io/tamil-brahmin-calendar/ and untick anything you don't want (all four are ticked by default). Then choose how to add it:

- **Separate calendars (recommended on iPhone and Mac):** one tap installs an Apple setup profile that adds each choice as its own subscribed calendar. Show or hide each one any time in the Calendar app under *Calendars*. iPhone marks the profile "Unverified" because it isn't signed; it only contains the calendar links, and can be removed in Settings → General → VPN & Device Management. On Google Calendar, add each calendar's link separately.
- **One calendar:** a single link with everything ticked. To change what's in it, subscribe again with a different mix.

The page also lists upcoming dates for whatever you've picked.

Reminders (6 PM the evening before and 6 AM on the day) come from your own calendar app – nothing is sent from this site.

- **iPhone/iPad:** turn **Remove Alerts** off in Subscription Details (it's on by default), or later in Settings → Calendar → Accounts → Subscribed Calendars.
- **Mac:** in the subscription dialog, untick **Remove: Alerts**.
- **Google Calendar:** Google ignores alerts in subscribed calendars. Open the calendar's settings and add a notification (for example, 1 day before at 6 PM). Google also refreshes subscribed calendars slowly – up to a day.

Subscribe to one mix only, or you'll see some events twice.

## How the dates are worked out

- Thirukanitham method, Lahiri ayanamsa, calculated for Chennai.
- **Amavasai tharpanam:** the day Amavasai covers most of the afternoon (aparahna). When it's close between two days, the event says so.
- **Masa pirappu tharpanam:** the day of the sun's transit. Night transits follow the Dharmasindhu punyakalam rule (Makara → next day, Kataka → previous day).
- **Mahalaya Paksham:** Prathamai to the next Shukla Prathamai, each day labelled by its afternoon tithi.
- **Ekadasi:** Smartha grihastha rule.
- **Daily star:** the nakshatram at sunrise, as in Tamil panchangams. If it changes before sunset, both are shown. Spot-checked against Drik Panchang (Chennai).
- Festival dates were checked against Drik Panchang's Chennai Tamil festival lists for 2027 and 2028.

Vakyam panchangams can put some dates a day later. For rituals, confirm with your family vadhyar.

## Updating

A GitHub Action rebuilds the files on the 1st of every month (`.github/workflows/refresh.yml`). To build locally:

```
pip install -r generator/requirements.txt
python generator/make_ics.py docs
```
