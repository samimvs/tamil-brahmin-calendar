# Tamil Brahmin calendar

Free calendar feeds for Tamil Brahmin (Smartha) tharpanam days, festivals and monthly vratams. Subscribe once in Apple Calendar or Google Calendar and the dates keep updating on their own.

## What's included

| Calendar | What's in it |
|---|---|
| Tharpanam | Every Amavasai (Thai, Aadi and Mahalaya marked), masa pirappu (sankramanam) tharpanam, all Mahalaya Paksham days, and grahanam visible from Chennai |
| Festivals | Pongal, Puthandu, Avani Avittam, Gayatri Japam, Varalakshmi Vratam, Vinayagar Chathurthi, Navaratri, Deepavali, Karthigai Deepam, Vaikunta Ekadasi and more |
| Monthly vratams | Ekadasi (Smartha dates), Pradosham, Sankatahara Chaturthi, Sashti, Pournami |
| All | Everything above in one calendar |

Each event shows the Tamil date and the tithi, star or transit times in IST. Every event has an alert at 6 PM the evening before.

## How to subscribe

Open the project page (GitHub Pages link in this repo's About section) and tap **Apple Calendar** or **Google Calendar** next to the calendar you want.

- **Apple Calendar on Mac:** in the subscription dialog, untick **Remove: Alerts** to keep the 6 PM reminders.
- **Google Calendar:** Google ignores alerts in subscribed calendars. Open the calendar's settings and add a notification (for example, 1 day before at 6 PM). Google also refreshes subscribed calendars slowly – up to a day.

Pick either **All** or the separate calendars – not both – or you'll see every event twice.

## How the dates are worked out

- Thirukanitham method, Lahiri ayanamsa, calculated for Chennai.
- **Amavasai tharpanam:** the day Amavasai covers most of the afternoon (aparahna). When it's close between two days, the event says so.
- **Masa pirappu tharpanam:** the day of the sun's transit. Night transits follow the Dharmasindhu punyakalam rule (Makara → next day, Kataka → previous day).
- **Mahalaya Paksham:** Prathamai to the next Shukla Prathamai, each day labelled by its afternoon tithi.
- **Ekadasi:** Smartha grihastha rule.
- Festival dates were checked against Drik Panchang's Chennai Tamil festival lists for 2027 and 2028.

Vakyam panchangams can put some dates a day later. For rituals, confirm with your family vadhyar.

## Updating

A GitHub Action rebuilds the files on the 1st of every month (`.github/workflows/refresh.yml`). To build locally:

```
pip install -r generator/requirements.txt
python generator/make_ics.py docs
```
