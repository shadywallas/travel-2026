# New Year Trip Destination Comparison

A small static website comparing city and activity trips for 24 Dec to 2 Jan (plus Japan in November for comparison, and the booked Tokyo trip, 24 Dec to 3 Jan), with day-by-day plans, recommended hotels, and links to TikTok, YouTube Shorts and photo searches for each activity.

## Files

- `index.html` - the page
- `data/trips.json` - destinations, average humidity, feels-like temperature, ratings (including monkey exposure, 0 to 5) and routes
- `data/itinerary.json` - day-by-day plans
- `data/activities.json` - activity names and the search words used for video and photo links
- `data/hotels.json` - recommended hotel per stop, with its Booking.com listing (`booking_url`) and photo (`image`); `booked` marks a stay that is already booked
- `data/todos.json` - the to-do list for the booked trip, shown at the top of the page in file order under each `group`; ticks are saved per browser under each task’s `id`, so keep an `id` when you reword a task
- `data/prices.json` - estimated costs for two people in US dollars, one row per cost line (see below)
- `data/climate.json` - late-December climate averages per city, used to work out the weather in `trips.json` (see Weather)
- `data/places.json` - the places of a trip with their coordinates, used for the Map buttons and the Google map (see Map)
- `data/maps.json` - the Google My Maps map of a trip (`map_id`), shown under the Trip map button
- `maps/japan-booked.kml` - the file to import into Google My Maps, built from `places.json` by `scripts/build_map.py`

To change the trip, edit the JSON files and commit; the page reads them on load.

## Prices

Each row in `data/prices.json` is one cost line:

```json
{ "country": "Thailand", "day": 2, "category": "activity", "item": "Four Islands longtail tour", "usd": 70, "source": "https://..." }
```

- `country` matches `country` in `trips.json`, and `day` matches `day` in `itinerary.json`. The page uses the itinerary to find the city for that day, so city totals follow the plan automatically.
- `day` 0 is for costs of the whole trip: international flights and visas.
- `category` is one of `transport`, `activity`, `accommodation`, `food`, `flights` or `visa`. Hotels have one `accommodation` row per night (the night of that day); a last day with no hotel night has a row with `usd` 0, which the page does not count as a night.
- `usd` is the total for both people, in whole US dollars.
- `source` is the page the price came from, or an empty string for an estimate.

The page adds the rows up into a total per day, per city and per destination, shown in the table, on the phone cards and inside each plan. To change a price, edit its row; to add a cost, add a row.

## Weather

The weather skill (below) works out `day_c`, `night_c`, `feels_c`, `humidity_pct`, `rain` and `rain_level` in `trips.json` from `data/climate.json`, which has one row per city with its December averages and the page they came from. Each city counts for its number of days in the day plan. Feels like is the heat index at the day temperature, using the afternoon humidity. Until the skill has been run for a destination, its weather values are earlier estimates and `data/climate.json` may not exist yet.

## Map

Japan (booked) has a Google map with a pin for the hotel, the airport and every planned place. The colour of a pin shows its day, and the icon inside shows the kind of place (hotel, food, temple, shopping and so on). Places that are not in the day plan can have a pin too, such as the UNIQLO and GU shops and the convenience stores closest to the hotel.

Each row in `data/places.json` is one pin:

```json
{ "country": "Japan (booked)", "id": "sensoji", "group": "asakusa", "layer": "Around the hotel (Asakusa)", "kind": "temple", "name": "Senso-ji temple", "days": [2, 7, 8],
  "lat": 35.7134, "lng": 139.79553, "maps_query": "Senso-ji Temple, Asakusa, Tokyo", "note": "...", "activities": ["Senso-ji and Nakamise street"] }
```

- `group` and `layer` put the pin in one layer of the map; pins of a group share a colour. Google My Maps allows at most 10 layers.
- `kind` picks the icon of the pin. The kinds and their icons are the `ICONS` list in `scripts/build_map.py`; a kind that is not in the list gets a plain pin.
- `days` are the days of the plan the place is visited; they go in front of the pin's name. Use `[]` for a place with no day, such as a shop.
- `maps_query` is the text the Map button searches for in Google Maps.
- `activities` lists the names in `activities.json` that happen at this place. Those activity buttons get a Map link. Every hotel card has a Map link too.

After changing the plan or `places.json`, rebuild the import file. The script also lists activities that have no place, places that name an activity the plan no longer has, and places whose kind has no icon:

```bash
python3 scripts/build_map.py
```

To put the map on Google (once, and again after a rebuild):

1. Open <https://www.google.com/maps/d/> signed in to your Google account and choose **Create a new map**.
2. Under the first layer choose **Import**, and upload `maps/japan-booked.kml`. For a rebuild, delete the old layers first. To replace one layer only, use **Add layer** and import a file that holds just that layer's `<Folder>`, then delete the old layer; the layer menu's **Reimport and merge** does not accept a KML file.
3. Choose **Share**, turn on **Anyone with this link can view**, and copy the link.
4. Put the part of the link after `mid=` into `map_id` in `data/maps.json`. The Trip map button then appears at the top of the plan.

On a phone, the map is in the Google Maps app under **You**, then **Maps**. It needs an internet connection.

## Updating prices and weather with Claude Code

Two project skills in `.claude/skills/` keep these up to date after you add a destination or city, change day plans, activities or hotels, or change a route's days:

- `/update-prices` finds the days whose plan changed since the prices were last updated, re-prices them and checks `prices.json` against the plans.
- `/update-weather` researches climate averages for any new city and recalculates the weather fields.

They run only when you ask, with the slash command or in words, such as "update the prices for the Maldives". Their scripts can also be run on their own from the repository root:

```bash
python3 .claude/skills/update-prices/scripts/check_prices.py --country Maldives
python3 .claude/skills/update-weather/scripts/weather.py          # add --write to save
```

## Publish with GitHub Pages

1. Create a new repository on GitHub and upload all files from this folder (keep the `data` folder).
2. In the repository, open **Settings**, then **Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**, select `main` and `/ (root)`, and save.
4. After a minute or two, the site is available at `https://<your-username>.github.io/<repository-name>/`.

Or from the command line:

```bash
cd site
git init
git add .
git commit -m "Add New Year trip comparison"
git branch -M main
git remote add origin https://github.com/<your-username>/<repository-name>.git
git push -u origin main
```

## Preview locally

The page loads its data with `fetch`, so open it through a local web server rather than double-clicking the file:

```bash
cd site
python3 -m http.server 8000
```

Then visit `http://localhost:8000`.
