# VoteApp

[![Tests](https://github.com/bugrapay/VoteApp/actions/workflows/tests.yml/badge.svg)](https://github.com/bugrapay/VoteApp/actions/workflows/tests.yml)

*[Türkçe](README.tr.md)*

The backend groundwork for a social voting app: a REST API for user accounts and a follow network, built with Flask and SQLite. **Voting itself was never built.** I started it in 2023 while learning backend development, and reworked it in 2026 to fix its bugs and security problems.

## Features

- Registration and login with JSON Web Tokens
- Hashed passwords; users can only change or delete their own account
- Follow and unfollow other users, with follower counts

## Getting started

```sh
pip install -r requirements.txt
python main.py
```

The API runs on `http://localhost:5000`. The database is created on the first run.

## Endpoints

| Method | Path | Token | Purpose |
|---|---|---|---|
| POST | `/users` | | Register |
| POST | `/login` | | Get an access token |
| GET | `/users`, `/users/<id>` | yes | List users, or show one |
| PATCH | `/users/<id>` | yes | Update your account |
| DELETE | `/users/<id>` | yes | Delete your account |
| POST | `/users/<id>/follow` | yes | Follow a user |
| DELETE | `/users/<id>/follow` | yes | Unfollow a user |

Requests and responses use JSON. Send the token as `Authorization: Bearer <token>`.

## Settings

Set these as environment variables. Both are optional.

| Variable | Purpose |
|---|---|
| `JWT_SECRET_KEY` | Signs the tokens. Without it, a random key is used and logins end on restart. |
| `DATABASE_URL` | SQLAlchemy address, SQLite by default |

## Tests

```sh
pip install pytest
pytest
```

## License

[MIT](LICENSE)
