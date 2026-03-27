from flask import Flask, render_template, request, redirect, session
from flask_mysqldb import MySQL
import os

app = Flask(__name__)
app.secret_key = "secret_key_here"

# MYSQL CONFIG
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = '246205723alekiI.'
app.config['MYSQL_DB'] = 'nchiru'

mysql = MySQL(app)

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# =====================================
# HOME PAGE
# =====================================

@app.route("/")
def home():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM houses")
    houses = cur.fetchall()
    return render_template("home.html", houses=houses)


# =====================================
# LANDLORD SIGNUP
# =====================================

@app.route("/landlord_signup", methods=["GET","POST"])
def landlord_signup():

    if request.method == "POST":

        name = request.form["fullname"]
        email = request.form["email"]
        phone = request.form["phone"]
        password = request.form["password"]

        cur = mysql.connection.cursor()

        cur.execute("""
        INSERT INTO landlords(fullname,email,phone,password)
        VALUES(%s,%s,%s,%s)
        """,(name,email,phone,password))

        mysql.connection.commit()

        return "Signup successful. Wait for admin approval."

    return render_template("landlord_signup.html")


# =====================================
# LANDLORD LOGIN
# =====================================

@app.route("/landlord_login", methods=["GET","POST"])
def landlord_login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        cur = mysql.connection.cursor()

        cur.execute("""
        SELECT * FROM landlords
        WHERE email=%s AND password=%s AND approved=1
        """,(email,password))

        landlord = cur.fetchone()

        if landlord:
            session["landlord"] = landlord[0]
            return redirect("/landlord_dashboard")

        else:
            return "Login failed or not approved."

    return render_template("landlord_login.html")


# =====================================
# ADMIN LOGIN
# =====================================

@app.route("/admin", methods=["GET","POST"])
def admin():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        cur = mysql.connection.cursor()

        cur.execute("""
        SELECT * FROM admin
        WHERE username=%s AND password=%s
        """,(username,password))

        admin = cur.fetchone()

        if admin:
            session["admin"] = True
            return redirect("/admin_dashboard")

        else:
            return "Invalid admin credentials."

    return render_template("admin_login.html")


# =====================================
# ADMIN DASHBOARD
# =====================================

@app.route("/admin_dashboard")
def admin_dashboard():

    if not session.get("admin"):
        return redirect("/admin")

    cur = mysql.connection.cursor()

    cur.execute("SELECT * FROM landlords WHERE approved=0")
    pending = cur.fetchall()

    cur.execute("SELECT * FROM houses")
    houses = cur.fetchall()

    cur.execute("""
    SELECT bookings.booking_id, bookings.tenant_name,
    bookings.tenant_phone, houses.house_name
    FROM bookings
    JOIN houses ON bookings.house_id = houses.house_id
    """)

    bookings = cur.fetchall()

    return render_template(
        "admin_dashboard.html",
        pending=pending,
        houses=houses,
        bookings=bookings
    )


# =====================================
# APPROVE LANDLORD
# =====================================

@app.route("/approve/<id>")
def approve(id):

    if not session.get("admin"):
        return redirect("/admin")

    cur = mysql.connection.cursor()

    cur.execute("""
    UPDATE landlords SET approved=1
    WHERE landlord_id=%s
    """,(id,))

    mysql.connection.commit()

    return redirect("/admin_dashboard")


# =====================================
# LANDLORD DASHBOARD
# =====================================

@app.route("/landlord_dashboard")
def landlord_dashboard():

    if not session.get("landlord"):
        return redirect("/landlord_login")

    landlord_id = session["landlord"]

    cur = mysql.connection.cursor()

    cur.execute("""
    SELECT * FROM houses
    WHERE landlord_id=%s
    """,(landlord_id,))

    houses = cur.fetchall()

    return render_template("landlord_dashboard.html", houses=houses)


# =====================================
# ADD HOUSE
# =====================================

@app.route("/add_house", methods=["GET","POST"])
def add_house():

    if not session.get("landlord"):
        return redirect("/landlord_login")

    if request.method == "POST":

        landlord_id = session["landlord"]

        name = request.form["name"]
        facilities = request.form["facilities"]
        lat = request.form["lat"]
        lng = request.form["lng"]

        image = request.files["image"]
        filename = image.filename

        image.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        cur = mysql.connection.cursor()

        cur.execute("""
        INSERT INTO houses(
        landlord_id,
        house_name,
        facilities,
        gps_latitude,
        gps_longitude,
        image,
        house_status
        )

        VALUES(%s,%s,%s,%s,%s,%s,'Available')
        """,(landlord_id,name,facilities,lat,lng,filename))

        mysql.connection.commit()

        return redirect("/landlord_dashboard")

    return render_template("add_house.html")


# =====================================
# DELETE HOUSE
# =====================================

@app.route("/delete_house/<id>")
def delete_house(id):

    if not session.get("landlord"):
        return redirect("/landlord_login")

    cur = mysql.connection.cursor()

    cur.execute("""
    DELETE FROM houses
    WHERE house_id=%s
    """,(id,))

    mysql.connection.commit()

    return redirect("/landlord_dashboard")


# =====================================
# HOUSE DETAILS
# =====================================

@app.route("/house/<id>")
def house_details(id):

    cur = mysql.connection.cursor()

    cur.execute("""
    SELECT * FROM houses
    WHERE house_id=%s
    """,(id,))

    house = cur.fetchone()

    return render_template("house_details.html", house=house)


# =====================================
# MAP VIEWER
# =====================================

@app.route("/mapviewer")
def mapviewer():

    cur = mysql.connection.cursor()

    cur.execute("""
    SELECT house_name,
    gps_latitude,
    gps_longitude,
    image,
    house_id,
    facilities
    FROM houses
    """)

    houses = cur.fetchall()

    return render_template("mapviewer.html", houses=houses)


# =====================================
# BOOK HOUSE
# =====================================

@app.route("/book/<house_id>", methods=["POST"])
def book(house_id):

    name = request.form["name"]
    phone = request.form["phone"]

    cur = mysql.connection.cursor()

    cur.execute("""
    UPDATE houses
    SET house_status='Booked'
    WHERE house_id=%s
    """,(house_id,))

    cur.execute("""
    INSERT INTO bookings(
    house_id,
    tenant_name,
    tenant_phone
    )

    VALUES(%s,%s,%s)
    """,(house_id,name,phone))

    mysql.connection.commit()

    return redirect(f"/house/{house_id}")


# =====================================
# UNBOOK HOUSE
# =====================================

@app.route("/unbook/<house_id>", methods=["POST"])
def unbook(house_id):

    cur = mysql.connection.cursor()

    cur.execute("""
    DELETE FROM bookings
    WHERE house_id=%s
    """,(house_id,))

    cur.execute("""
    UPDATE houses
    SET house_status='Available'
    WHERE house_id=%s
    """,(house_id,))

    mysql.connection.commit()

    return redirect(f"/house/{house_id}")


# =====================================
# RUN APP
# =====================================

if __name__ == "__main__":

    if not os.path.exists("static/uploads"):
        os.makedirs("static/uploads")

    app.run(debug=True)