from flask import Flask, render_template, request, session, redirect, url_for
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime

app = Flask(__name__)
app.secret_key = "ecommerce_project_2026"

# MongoDB Connection
client = MongoClient("mongodb://localhost:27017/")
db = client["ecommerce_db"]

users = db["users"]
products = db["products"]
orders = db["orders"]
cart_collection = db["cart"]



@app.route("/")
def home():
    return render_template("index.html")



@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = users.find_one({
            "email": email,
            "password": password
        })

        if user:

            session["customer"] = user["fullname"]

            return redirect(url_for("home"))

        else:

            return "Invalid Email or Password"

    success = request.args.get("success")

    return render_template("login.html", success=success)


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        user = {
            "fullname": request.form["fullname"],
            "email": request.form["email"],
            "mobile": request.form["mobile"],
            "address": request.form["address"],
            "password": request.form["password"]
        }

        users.insert_one(user)

        return redirect(url_for("login", success=1))

    return render_template("register.html")


@app.route("/products")
def products_page():

    all_products = products.find()

    return render_template(
        "products.html",
        products=all_products
    )



@app.route("/cart")
def cart():

    if "customer" not in session:
        return redirect(url_for("login"))

    cart_items = cart_collection.find({
        "customer": session["customer"]
    })

    total = 0

    for item in cart_items:
        total += int(item["price"])

    cart_items = cart_collection.find({
        "customer": session["customer"]
    })

    return render_template(
        "cart.html",
        cart_items=cart_items,
        total=total
    )



@app.route("/orders")
def orders_page():

    if "customer" not in session:
        return redirect(url_for("login"))

    customer_orders = orders.find({
        "customer": session["customer"]
    }).sort("date", -1)

    return render_template(
        "orders.html",
        customer_orders=customer_orders
    )





@app.route("/checkout", methods=["GET", "POST"])
def checkout():

    if "customer" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        session["name"] = request.form["name"]
        session["mobile"] = request.form["mobile"]
        session["address"] = request.form["address"]

        total = 0

        cart_items = cart_collection.find({
            "customer": session["customer"]
        })

        for item in cart_items:
            total += int(item["price"])

        session["total"] = total

        return redirect(url_for("payment"))

    return render_template("checkout.html")


@app.route("/adminlogin", methods=["GET", "POST"])
def adminlogin():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        
        if email == "admin@gmail.com" and password == "admin123":

            session["admin"] = email

            return redirect(url_for("admin"))

        return "Invalid Admin Credentials"

    return render_template("adminlogin.html")


@app.route("/admin")
def admin():

    if "admin" not in session:
        return redirect(url_for("adminlogin"))

    return render_template("admin.html")


@app.route("/addproduct", methods=["GET", "POST"])
def addproduct():

    if "admin" not in session:
        return redirect(url_for("adminlogin"))

    if request.method == "POST":

        product = {
            "name": request.form["name"],
            "price": request.form["price"],
            "description": request.form["description"]
        }

        products.insert_one(product)

        return redirect(url_for("manageproducts", success=1))

    return render_template("addproduct.html")



@app.route("/manageproducts")
def manageproducts():

    if "admin" not in session:
        return redirect(url_for("adminlogin"))

    all_products = products.find()

    success = request.args.get("success")

    return render_template(
        "manageproducts.html",
        products=all_products,
        success=success
    )



@app.route("/inventory")
def inventory():

    if "admin" not in session:
        return redirect(url_for("adminlogin"))

    all_products = products.find()

    total_products = products.count_documents({})

    return render_template(
        "inventory.html",
        products=all_products,
        total_products=total_products
    )


@app.route("/reports")
def reports():

    if "admin" not in session:
        return redirect(url_for("adminlogin"))

    total_customers = users.count_documents({})

    total_products = products.count_documents({})

    total_orders = orders.count_documents({})

    sales = 0

    all_orders = orders.find()

    for order in all_orders:
        sales += int(order["total"])

    return render_template(

        "reports.html",

        customers=total_customers,

        products=total_products,

        orders=total_orders,

        sales=sales

    )

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))


@app.route("/addtocart/<product_id>")
def addtocart(product_id):

    if "customer" not in session:
        return redirect(url_for("login"))

    product = products.find_one({
        "_id": ObjectId(product_id)
    })

    if product:

        cart_collection.insert_one({

            "customer": session["customer"],
            "product_id": product["_id"],
            "name": product["name"],
            "price": product["price"],
            "description": product["description"]

        })

    return redirect(url_for("cart"))

@app.route("/ordersuccess")
def ordersuccess():
    return render_template("ordersuccess.html")

@app.route("/removefromcart/<cart_id>")
def removefromcart(cart_id):

    cart_collection.delete_one({
        "_id": ObjectId(cart_id)
    })

    return redirect(url_for("cart"))

@app.route("/deleteproduct/<product_id>")
def deleteproduct(product_id):

    if "admin" not in session:
        return redirect(url_for("adminlogin"))

    products.delete_one({
        "_id": ObjectId(product_id)
    })

    return redirect(url_for("manageproducts"))

@app.route("/payment")
def payment():

    if "customer" not in session:
        return redirect(url_for("login"))

    return render_template(
        "payment.html",
        total=session["total"]
    )

@app.route("/paymentsuccess", methods=["POST"])
def paymentsuccess():

    payment = request.form["payment"]

    cart_items = list(cart_collection.find({
        "customer": session["customer"]
    }))

    total = session["total"]

    order = {

        "customer": session["customer"],
        "name": session["name"],
        "mobile": session["mobile"],
        "address": session["address"],
        "payment": payment,
        "products": cart_items,
        "total": total,
        "status": "Pending",
        "date": datetime.now()

    }

    orders.insert_one(order)

    cart_collection.delete_many({
        "customer": session["customer"]
    })

    return redirect(url_for("ordersuccess"))
if __name__ == "__main__":
    app.run(debug=True, port=5001)