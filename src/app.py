"""Flask web application for managing warehouses."""

# Route handlers live with the application factory so they can share the
# configured database connection.
# pylint: disable=too-many-statements

import math
import os
import secrets
import sqlite3

from flask import Flask, flash, g, redirect, render_template, request, url_for

from .varasto import Varasto


def create_app(test_config=None):
    """Create and configure the Flask application."""
    application = Flask(__name__)
    application.config.from_mapping(
        DATABASE=os.path.join(application.instance_path, "warehouse.sqlite3"),
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    )
    if test_config:
        application.config.update(test_config)

    os.makedirs(application.instance_path, exist_ok=True)

    with sqlite3.connect(application.config["DATABASE"]) as database:
        database.execute(
            """CREATE TABLE IF NOT EXISTS warehouses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                capacity REAL NOT NULL,
                stock REAL NOT NULL DEFAULT 0
            )"""
        )

    def get_db():
        if "database" not in g:
            g.database = sqlite3.connect(application.config["DATABASE"])
            g.database.row_factory = sqlite3.Row
        return g.database

    @application.teardown_appcontext
    def close_db(_error=None):
        database = g.pop("database", None)
        if database is not None:
            database.close()

    @application.get("/")
    def index():
        warehouses = get_db().execute(
            "SELECT id, name, capacity, stock FROM warehouses ORDER BY id"
        ).fetchall()
        return render_template("index.html", warehouses=warehouses)

    @application.post("/warehouses")
    def create_warehouse():
        name = request.form.get("name", "").strip()
        try:
            capacity = float(request.form.get("capacity", ""))
        except ValueError:
            capacity = -1

        if not name or not math.isfinite(capacity) or capacity < 0:
            flash("Enter a name and a valid non-negative capacity.")
        else:
            get_db().execute(
                "INSERT INTO warehouses (name, capacity, stock) "
                "VALUES (?, ?, 0)",
                (name, capacity),
            )
            get_db().commit()
            flash(f"Warehouse '{name}' created.")
        return redirect(url_for("index"))

    @application.post("/warehouses/<int:warehouse_id>/delete")
    def delete_warehouse(warehouse_id):
        database = get_db()
        cursor = database.execute(
            "DELETE FROM warehouses WHERE id = ?", (warehouse_id,)
        )
        if cursor.rowcount == 0:
            return "Not found", 404
        database.commit()
        flash("Warehouse deleted.")
        return redirect(url_for("index"))

    @application.post("/warehouses/<int:warehouse_id>/<action>")
    def change_stock(warehouse_id, action):
        if action not in ("add", "remove"):
            return "Not found", 404

        try:
            amount = float(request.form.get("amount", ""))
        except ValueError:
            amount = -1
        if not math.isfinite(amount) or amount <= 0:
            flash("Enter a valid positive amount.")
            return redirect(url_for("index"))

        database = get_db()
        warehouse = database.execute(
            "SELECT id, name, capacity, stock FROM warehouses WHERE id = ?",
            (warehouse_id,),
        ).fetchone()
        if warehouse is None:
            return "Not found", 404

        stock = Varasto(warehouse["capacity"], warehouse["stock"])
        if action == "add":
            stock.lisaa_varastoon(amount)
        else:
            stock.ota_varastosta(amount)
        database.execute(
            "UPDATE warehouses SET stock = ? WHERE id = ?",
            (stock.saldo, warehouse_id),
        )
        database.commit()
        flash(f"Stock updated for '{warehouse['name']}'.")
        return redirect(url_for("index"))

    return application


app = create_app()
