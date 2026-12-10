import click
from flask import current_app

from app.extensions import db
from app.models import Court, User, Venue


def register_commands(app):
    @app.cli.command("seed-demo")
    def seed_demo():
        """Insert the local demo venues and courts if they are missing."""
        venues = [
            {
                "name": "Riverside Sports Club",
                "slug": "riverside-sports-club",
                "sport": "Tennis",
                "address": "18 River Walk",
                "description": "Outdoor hard courts beside the river, with evening lighting.",
                "image_url": "https://images.unsplash.com/photo-1622279457486-62dcc4a431d6?auto=format&fit=crop&w=1200&q=85",
                "courts": [("Court 1", "Hard", 28), ("Court 2", "Hard", 24)],
            },
            {
                "name": "Northside Football Grounds",
                "slug": "northside-football-grounds",
                "sport": "Football",
                "address": "240 North Avenue",
                "description": "Five-a-side pitches with quality turf and changing rooms.",
                "image_url": "https://images.unsplash.com/photo-1522778119026-d647f0596c20?auto=format&fit=crop&w=1200&q=85",
                "courts": [("Pitch A", "Artificial turf", 60), ("Pitch B", "Artificial turf", 55)],
            },
            {
                "name": "Eastside Racquet Hall",
                "slug": "eastside-racquet-hall",
                "sport": "Badminton",
                "address": "6 Market Lane",
                "description": "Bright indoor courts with equipment hire available on site.",
                "image_url": "https://images.unsplash.com/photo-1626224583764-f87db24ac4ea?auto=format&fit=crop&w=1200&q=85",
                "courts": [("Court A", "Wood", 20), ("Court B", "Wood", 20)],
            },
        ]
        created = 0
        for item in venues:
            venue = Venue.query.filter_by(slug=item["slug"]).first()
            if venue is None:
                venue = Venue(**{key: item[key] for key in ("name", "slug", "sport", "address", "description", "image_url")})
                db.session.add(venue)
                db.session.flush()
                for court_name, surface, rate in item["courts"]:
                    db.session.add(Court(venue_id=venue.id, name=court_name, surface=surface, hourly_rate=rate))
                created += 1
        db.session.commit()
        click.echo(f"Demo data ready ({created} venues added).")

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.option("--name", default="Sports Booking Admin", show_default=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(email, name, password):
        """Create or promote an administrator account."""
        normalized_email = email.strip().lower()
        user = User.query.filter_by(email=normalized_email).first()
        if user is None:
            user = User(name=name.strip(), email=normalized_email)
            db.session.add(user)
        user.name = name.strip()
        user.is_admin = True
        user.set_password(password)
        db.session.commit()
        click.echo(f"Administrator ready: {normalized_email}")