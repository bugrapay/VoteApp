"""VoteApp: a Flask REST API for user accounts and a follow network."""
import os
import secrets
from datetime import datetime, timezone

from flask import Flask, abort, jsonify, request
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    get_jwt_identity,
    jwt_required,
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()
jwt = JWTManager()

REQUIRED_FIELDS = ("name", "surname", "username", "email", "password")


class Follow(db.Model):
    follower_id = db.Column(db.ForeignKey("user.id"), primary_key=True)
    followed_id = db.Column(db.ForeignKey("user.id"), primary_key=True)
    timestamp = db.Column(db.DateTime, nullable=False,
                          default=lambda: datetime.now(timezone.utc))


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    name = db.Column(db.String, nullable=False)
    surname = db.Column(db.String, nullable=False)
    password_hash = db.Column(db.String, nullable=False)
    location = db.Column(db.String)

    followers = db.relationship("Follow", foreign_keys=Follow.followed_id,
                                cascade="all, delete-orphan")
    following = db.relationship("Follow", foreign_keys=Follow.follower_id,
                                cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {"id": self.id, "username": self.username, "name": self.name,
                "surname": self.surname, "location": self.location,
                "followers": len(self.followers), "following": len(self.following)}


def json_body(*required):
    """Return the JSON body, or abort with 400 if a required string is missing."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "JSON body expected")
    missing = [f for f in required
               if not isinstance(data.get(f), str) or not data[f].strip()]
    if missing:
        abort(400, "Missing fields: " + ", ".join(missing))
    return data


def own_account(user_id):
    """Return the user, or abort unless the token belongs to that user."""
    if get_jwt_identity() != str(user_id):
        abort(403, "You can only change your own account")
    return db.get_or_404(User, user_id)


def current_user():
    return db.get_or_404(User, int(get_jwt_identity()))


def commit_user():
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        abort(409, "Username or email is already in use")


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///voteapp.db"),
        # Without JWT_SECRET_KEY a random key is used, so tokens end on restart.
        JWT_SECRET_KEY=os.environ.get("JWT_SECRET_KEY") or secrets.token_hex(32),
    )
    app.config.update(config or {})
    db.init_app(app)
    jwt.init_app(app)

    for code in (400, 403, 404, 409):
        app.register_error_handler(
            code, lambda e: (jsonify(msg=e.description), e.code))

    @app.post("/login")
    def login():
        data = json_body("username", "password")
        user = User.query.filter_by(username=data["username"]).first()
        if user is None or not user.check_password(data["password"]):
            return jsonify(msg="Wrong username or password"), 401
        return jsonify(access_token=create_access_token(identity=str(user.id)))

    @app.get("/users")
    @jwt_required()
    def list_users():
        return jsonify([u.to_dict() for u in User.query.order_by(User.username)])

    @app.post("/users")
    def create_user():
        data = json_body(*REQUIRED_FIELDS)
        user = User(location=data.get("location"),
                    **{f: data[f] for f in REQUIRED_FIELDS if f != "password"})
        user.set_password(data["password"])
        db.session.add(user)
        commit_user()
        return jsonify(user.to_dict()), 201

    @app.get("/users/<int:user_id>")
    @jwt_required()
    def get_user(user_id):
        return jsonify(db.get_or_404(User, user_id).to_dict())

    @app.patch("/users/<int:user_id>")
    @jwt_required()
    def update_user(user_id):
        user = own_account(user_id)
        data = json_body()
        changes = [f for f in REQUIRED_FIELDS if f in data]
        json_body(*changes)
        for field in changes:
            if field == "password":
                user.set_password(data[field])
            else:
                setattr(user, field, data[field])
        if "location" in data:
            user.location = data["location"]
        commit_user()
        return jsonify(user.to_dict())

    @app.delete("/users/<int:user_id>")
    @jwt_required()
    def delete_user(user_id):
        db.session.delete(own_account(user_id))
        db.session.commit()
        return "", 204

    @app.post("/users/<int:user_id>/follow")
    @jwt_required()
    def follow(user_id):
        me, other = current_user(), db.get_or_404(User, user_id)
        if me.id == other.id:
            abort(400, "You cannot follow yourself")
        if db.session.get(Follow, (me.id, other.id)) is None:
            db.session.add(Follow(follower_id=me.id, followed_id=other.id))
            db.session.commit()
        return jsonify(msg=f"You are now following {other.username}")

    @app.delete("/users/<int:user_id>/follow")
    @jwt_required()
    def unfollow(user_id):
        me, other = current_user(), db.get_or_404(User, user_id)
        link = db.session.get(Follow, (me.id, other.id))
        if link:
            db.session.delete(link)
            db.session.commit()
        return jsonify(msg=f"You no longer follow {other.username}")

    with app.app_context():
        db.create_all()

    return app


if __name__ == "__main__":
    create_app().run()
