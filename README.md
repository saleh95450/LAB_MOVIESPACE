# MovieSpace

The authentication lab adds registration and sign-in and associates new reviews with their signed-in author. The latest permissions lab gives the **Editors** group view/add/change/delete permissions for movies and actors only, and the **Moderators** group permission to delete reviews only. Each action is checked on the server and its controls are shown only to authorized users. Active staff/superusers retain their existing access; separate gallery management remains restricted to them. Public browsing remains available. Older anonymous reviews are preserved and labeled as legacy reviews. These requirements supersede the no-accounts rule in the original brief below.

The original project requirements are preserved below.

The GitHub submission includes the prepared SQLite database (`db.sqlite3`) and movie/actor artwork (`media/`).

# Build a Movie Website named "MovieSpace"

Build a movie website inspired by IMDb. Visitors can discover movies, explore their casts, write reviews, and manage the movies and actors on the site. Build the whole site without accounts, login, or authentication.

Use Django’s **Model–View–Template (MVT)** pattern and **function-based views**.

## Build a welcoming home page

- **Recent or top movies.** Show recently released movies or movies with the highest average review scores. Link each movie to its detail page.
- **Top actors.** You can rank actors by how many movies they appear in on your site. Link each actor to their detail page.
- **Latest reviews.** Show the newest reviews first. Include the review text, score, and a link to the movie.

Use clear section headings, consistent spacing, and cards for movies and actors. Show the featured image on each movie card and the avatar on each actor card.

## Let visitors browse, search, and filter

On the **All Movies** page, let visitors search by title and filter by **category** and **age rating**. Use a dropdown for each filter with an option to show all values. Visitors should be able to use the filters on their own or together with a title search. For example, searching for `night` with **Horror** and **16+** selected should show only horror movies rated 16+ with `night` in the title.

Keep the search text and selected filters visible after applying them. Add a **Reset** button that clears the search and filters so visitors can see all movies again.

On the **All Actors** page, let visitors search by name. Movie and actor searches should match part of a title or name and work regardless of capitalization. Show a friendly message when there are no matches.

On the **Movie Details** page, show the title, description, release year, category, age rating, cast, and reviews. Each actor’s name should link to their **Actor Details** page. On that page, show the actor’s name, a short bio, and links to the movies they appear in.

## Movie images & actor avatars

- Give each movie one **featured image**. Use it on movie cards and as the main image on the movie’s detail page.
- Give each movie a **gallery** that can hold multiple images. Show the gallery below the movie information on its detail page.
- Give each actor one **avatar**. Show it on the actor’s detail page, on actor cards, and next to their name in a movie’s cast.

## Let visitors write reviews

On each movie’s detail page, add a form where visitors can write a review and give the movie a **score from 1 to 5**. After they submit it, show the review on that movie’s page.

The **age rating** applies to the movie and describes who it is suitable for, such as **PG** or **16+**. The **review score** belongs to a visitor’s review and shows how much they liked the movie. The **category** describes the kind of movie, such as **Horror**, **Action**, or **Comedy**.

## Manage movies & actors

Let visitors **add, edit, and delete** movies and actors. Put an **Add Movie** link on the movies list and an **Add Actor** link on the actors list. Put **Edit** and **Delete** links on the relevant detail pages.

The movie form should let visitors select actors for the cast. Before deleting a movie or actor, show a confirmation page that names the item and lets visitors cancel.

On the movie forms, let visitors upload or replace the featured image. Once a movie is saved, let visitors add and remove individual gallery images on **Edit Movie**. On the actor forms, let visitors upload or replace the avatar.

## Required pages

| Page | What it contains |
| --- | --- |
| Home | Movie cards with featured images, top actors with avatars, and latest reviews. |
| All Movies | Movie cards, title search, category and age rating filters, and an **Add Movie** link. |
| Movie Details | Featured image, movie information, gallery, cast links, reviews, a review form, and edit and delete links. |
| Add Movie | A form to create a movie, select its cast, and upload a featured image. |
| Edit Movie | A form filled with the movie’s current information and cast, a featured image upload, and controls to add or remove gallery images. |
| Delete Movie | A page to confirm or cancel deletion. |
| All Actors | Actor cards with avatars, name search, and an **Add Actor** link. |
| Actor Details | Avatar, name, bio, links to their movies, and edit and delete links. |
| Add Actor | A form to create an actor and upload an avatar. |
| Edit Actor | A form filled with the actor’s current information and an option to replace their avatar. |
| Delete Actor | A page to confirm or cancel deletion. |

## Required models and fields

### `Movie`

| Field | Django field type | What it stores |
| --- | --- | --- |
| `title` | `CharField` | The movie’s title. |
| `description` | `TextField` | A short summary of the movie. |
| `release_year` | `PositiveSmallIntegerField` | The year the movie was released. |
| `category` | `CharField` with choices | One category, such as Horror, Action, or Comedy. |
| `age_rating` | `CharField` with choices | One age rating, such as PG or 16+. |
| `cast` | `ManyToManyField` to `Actor` | The actors who appear in the movie. |
| `featured_image` | `ImageField` | The main image shown on movie cards and the movie’s detail page. |

### `Actor`

| Field | Django field type | What it stores |
| --- | --- | --- |
| `name` | `CharField` | The actor’s name. |
| `bio` | `TextField` | A short biography. |
| `avatar` | `ImageField` | The actor’s profile picture. |

A movie can have many actors, and an actor can appear in many movies. Use the same relationship to show the cast on the movie page and the film list on the actor page.

### `Review`

| Field | Django field type | What it stores |
| --- | --- | --- |
| `movie` | `ForeignKey` to `Movie` | The movie being reviewed. Use `on_delete=models.CASCADE` so deleting a movie also deletes its reviews. |
| `text` | `TextField` | The written review. |
| `score` | `PositiveSmallIntegerField` with choices | A whole number from 1 to 5. |
| `created_at` | `DateTimeField` with `auto_now_add=True` | When the review was posted, so you can show the newest reviews first. |

### `MovieImage`

| Field | Django field type | What it stores |
| --- | --- | --- |
| `movie` | `ForeignKey` to `Movie` | The movie the image belongs to. Use `on_delete=models.CASCADE` so deleting the movie also deletes its gallery records. |
| `image` | `ImageField` | One image in the movie’s gallery. |

Django creates an `id` field for each model automatically. Set a maximum length for each `CharField`.


## Organize your Django project

- Use **models** to store data, **function-based views** to handle requests, and **templates** to display pages.
- Use separate apps where it makes sense. For example, a `movies` app can handle movies, galleries, and reviews, and an `actors` app can handle actors.
- Use Django forms to validate input and display clear messages when a field needs fixing. Use `GET` for search and filters, and `POST` with a CSRF token for forms that save or delete data.
- Use Pillow with Django’s `ImageField`. For image uploads, set the form’s `enctype` to `multipart/form-data` and pass `request.FILES` to the Django form. Set `MEDIA_ROOT` and `MEDIA_URL`, then add a URL pattern to serve uploaded files during local development.

## Shared navigation and footer

Create a **`base.html`** template with a **navigation bar at the top** and a **footer at the bottom**. Put **Home**, **Movies**, and **Actors** links in the navigation bar. The footer can show the site name and a short credit line.

Use **template inheritance** so every page, including forms and delete confirmation pages, shares the same navigation, footer, and styling. Define a content block in `base.html` and fill it in each page template.

## Before you finish

1. Add a few movies with featured images and actors with avatars. Give the movies different categories and age ratings, and make sure one actor appears in at least two movies.
2. On **All Movies**, try a partial title search, combine it with both filters, and reset the results. On **All Actors**, try searching for part of an actor’s name.
3. Open a movie, follow a cast link, and open another movie from that actor’s page.
4. Post a review and check that it appears on the right movie page and under **Latest reviews** on the home page.
5. Upload two gallery images on **Edit Movie**. Check that both appear on **Movie Details**, then remove one and check the gallery again.
6. Edit and delete a sample movie and actor. Check that the navigation and footer are visible throughout.
