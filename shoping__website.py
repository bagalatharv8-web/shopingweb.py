from flask import Flask, jsonify, render_template, request, session

app = Flask(__name__)
app.secret_key = "carrycraft-dev-secret-change-in-production"

# Canonical CarryCraft Bag Catalog
PRODUCTS = {
    "nomad": {
        "id": "nomad",
        "name": "Nomad 28L Commuter Pack",
        "category": "Backpacks",
        "color": "Matte Black",
        "price": 128.00,
        "image": "/static/images/bag_backpack_black.jpg",
    },
    "verve": {
        "id": "verve",
        "name": "Verve Waxed Canvas Tote",
        "category": "Totes",
        "color": "Olive",
        "price": 84.00,
        "image": "/static/images/bag_tote_olive.jpg",
    },
    "metro": {
        "id": "metro",
        "name": "Metro Ripstop Sling 6L",
        "category": "Crossbody & Slings",
        "color": "Warm Sand",
        "price": 52.00,
        "image": "/static/images/bag_crossbody_sand.jpg",
    },
    "duffel": {
        "id": "duffel",
        "name": "Weekender 45L Duffel",
        "category": "Travel & Duffels",
        "color": "Crimson Berry",
        "price": 145.00,
        "image": "/static/images/bag_duffel_crimson.jpg",
    },
    "courier": {
        "id": "courier",
        "name": "Courier 16L Tech Messenger",
        "category": "Backpacks",
        "color": "Deep Navy",
        "price": 112.00,
        "image": "/static/images/bag_messenger_navy.jpg",
    },
    "aero": {
        "id": "aero",
        "name": "Aero Cabin Carry-On 38L",
        "category": "Carry-On Luggage",
        "color": "Slate",
        "price": 198.00,
        "image": "/static/images/bag_carryon_slate.jpg",
    },
}


def get_cart_dict():
    if "cart" not in session:
        session["cart"] = {"nomad": 1, "verve": 1, "metro": 1}
    return session["cart"]


def build_cart_summary():
    cart = get_cart_dict()
    items = []
    subtotal = 0.0
    total_count = 0

    for product_id, qty in cart.items():
        product = PRODUCTS.get(product_id)
        if not product or qty <= 0:
            continue
        line_total = round(product["price"] * qty, 2)
        subtotal += line_total
        total_count += qty
        items.append({**product, "qty": qty, "line_total": line_total})

    shipping = 0.0 if subtotal == 0 or subtotal >= 75.0 else 12.0
    tax = round(subtotal * 0.08, 2)
    total = round(subtotal + shipping + tax, 2)

    return {
        "items": items,
        "count": total_count,
        "subtotal": round(subtotal, 2),
        "shipping": shipping,
        "tax": tax,
        "total": total,
    }


# ---------- Page Routes ----------

@app.route("/")
def storefront():
    return render_template("StorefrontHome.html", products=list(PRODUCTS.values()))


@app.route("/catalog")
def catalog():
    category = request.args.get("category", "All")
    query = request.args.get("q", "").strip().lower()
    filtered = [
        p for p in PRODUCTS.values()
        if (category == "All" or p["category"] == category)
        and (not query or query in p["name"].lower() or query in p["category"].lower())
    ]
    return render_template("ProductCatalog.html", products=filtered, category=category)


@app.route("/product/<product_id>")
def product_detail(product_id):
    product = PRODUCTS.get(product_id, PRODUCTS["nomad"])
    return render_template("ProductDetail.html", product=product)


@app.route("/cart")
def cart_checkout():
    return render_template("CartCheckout.html", cart=build_cart_summary())


# ---------- Cart API (Add / Update / Remove) ----------

@app.route("/api/cart", methods=["GET"])
def api_get_cart():
    return jsonify(build_cart_summary())


@app.route("/api/cart/add", methods=["POST"])
def api_add_product():
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    qty = int(data.get("qty", 1))

    if product_id not in PRODUCTS:
        return jsonify({"error": "Product not found"}), 404

    cart = get_cart_dict()
    cart[product_id] = cart.get(product_id, 0) + max(1, qty)
    session.modified = True
    return jsonify(build_cart_summary())


@app.route("/api/cart/update", methods=["POST"])
def api_update_product():
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    qty = int(data.get("qty", 0))

    cart = get_cart_dict()
    if qty <= 0:
        cart.pop(product_id, None)
    elif product_id in PRODUCTS:
        cart[product_id] = qty

    session.modified = True
    return jsonify(build_cart_summary())


@app.route("/api/cart/remove", methods=["POST"])
def api_remove_product():
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")

    cart = get_cart_dict()
    cart.pop(product_id, None)
    session.modified = True
    return jsonify(build_cart_summary())


@app.route("/api/checkout", methods=["POST"])
def api_checkout():
    summary = build_cart_summary()
    if summary["count"] == 0:
        return jsonify({"error": "Your bag is empty"}), 400

    session["cart"] = {}
    session.modified = True
    return jsonify({
        "status": "confirmed",
        "order_id": "CC-84920",
        "total_charged": summary["total"],
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)