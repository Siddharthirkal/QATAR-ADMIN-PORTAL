from datetime import datetime, timedelta
import secrets

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from config import Config
from models import db, Admin, Opportunity, PasswordResetToken

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = "home"
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, int(user_id))


@app.route("/")
def home():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return render_template("admin.html", logged_in=False)


@app.route("/signup", methods=["POST"])
def signup():
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not full_name or not email or not password or not confirm_password:
        flash("All fields are required.", "error")
        return redirect(url_for("home"))

    if len(password) < 8:
        flash("Password must be at least 8 characters.", "error")
        return redirect(url_for("home"))

    if password != confirm_password:
        flash("Passwords do not match.", "error")
        return redirect(url_for("home"))

    existing_admin = Admin.query.filter_by(email=email).first()
    if existing_admin:
        flash("Account already exists.", "error")
        return redirect(url_for("home"))

    admin = Admin(
        full_name=full_name,
        email=email,
        password_hash=generate_password_hash(password)
    )
    db.session.add(admin)
    db.session.commit()

    flash("Account created successfully. Please sign in.", "success")
    return redirect(url_for("home"))


@app.route("/login", methods=["POST"])
def login():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    remember = bool(request.form.get("remember"))

    admin = Admin.query.filter_by(email=email).first()

    if not admin or not check_password_hash(admin.password_hash, password):
        flash("Invalid email or password.", "error")
        return redirect(url_for("home"))

    login_user(admin, remember=remember)
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
@login_required
def dashboard():
    opportunities = Opportunity.query.filter_by(admin_id=current_user.id).order_by(Opportunity.created_at.desc()).all()
    return render_template(
        "admin.html",
        logged_in=True,
        opportunities=opportunities,
        admin_name=current_user.full_name
    )


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "success")
    return redirect(url_for("home"))


@app.route("/forgot-password", methods=["POST"])
def forgot_password():
    email = request.form.get("email", "").strip().lower()
    admin = Admin.query.filter_by(email=email).first()

    if admin:
        token = secrets.token_urlsafe(32)
        reset = PasswordResetToken(
            admin_id=admin.id,
            token=token,
            expires_at=datetime.utcnow() + timedelta(hours=1)
        )
        db.session.add(reset)
        db.session.commit()

        print(f"RESET LINK: http://127.0.0.1:5000/reset-password/{token}")

    flash("If the email is registered, a reset link has been generated.", "success")
    return redirect(url_for("home"))


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    reset = PasswordResetToken.query.filter_by(token=token, used=False).first()

    if not reset or reset.expires_at < datetime.utcnow():
        flash("This reset link is invalid or has expired.", "error")
        return redirect(url_for("home"))

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return redirect(url_for("reset_password", token=token))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("reset_password", token=token))

        admin = db.session.get(Admin, reset.admin_id)
        admin.password_hash = generate_password_hash(password)
        reset.used = True
        db.session.commit()

        flash("Password reset successful. Please sign in.", "success")
        return redirect(url_for("home"))

    return render_template("reset_password.html", token=token)


@app.route("/opportunities/create", methods=["POST"])
@login_required
def create_opportunity():
    name = request.form.get("name", "").strip()
    duration = request.form.get("duration", "").strip()
    start_date = request.form.get("start_date", "").strip()
    description = request.form.get("description", "").strip()
    skills = request.form.get("skills", "").strip()
    category = request.form.get("category", "").strip()
    future_opportunities = request.form.get("future_opportunities", "").strip()
    maximum_applicants = request.form.get("maximum_applicants", "").strip()

    if not name or not duration or not start_date or not description or not skills or not category or not future_opportunities:
        return jsonify({"success": False, "message": "Please fill all required fields."}), 400

    opportunity = Opportunity(
        name=name,
        duration=duration,
        start_date=start_date,
        description=description,
        skills=skills,
        category=category,
        future_opportunities=future_opportunities,
        maximum_applicants=int(maximum_applicants) if maximum_applicants else None,
        admin_id=current_user.id
    )

    db.session.add(opportunity)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Opportunity created successfully.",
        "opportunity": serialize_opportunity(opportunity)
    })


@app.route("/opportunities/<int:opportunity_id>/edit", methods=["POST"])
@login_required
def edit_opportunity(opportunity_id):
    opportunity = Opportunity.query.filter_by(
        id=opportunity_id,
        admin_id=current_user.id
    ).first_or_404()

    name = request.form.get("name", "").strip()
    duration = request.form.get("duration", "").strip()
    start_date = request.form.get("start_date", "").strip()
    description = request.form.get("description", "").strip()
    skills = request.form.get("skills", "").strip()
    category = request.form.get("category", "").strip()
    future_opportunities = request.form.get("future_opportunities", "").strip()
    maximum_applicants = request.form.get("maximum_applicants", "").strip()

    if not name or not duration or not start_date or not description or not skills or not category or not future_opportunities:
        return jsonify({"success": False, "message": "Please fill all required fields."}), 400

    opportunity.name = name
    opportunity.duration = duration
    opportunity.start_date = start_date
    opportunity.description = description
    opportunity.skills = skills
    opportunity.category = category
    opportunity.future_opportunities = future_opportunities
    opportunity.maximum_applicants = int(maximum_applicants) if maximum_applicants else None

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Opportunity updated successfully.",
        "opportunity": serialize_opportunity(opportunity)
    })


@app.route("/opportunities/<int:opportunity_id>/delete", methods=["POST"])
@login_required
def delete_opportunity(opportunity_id):
    opportunity = Opportunity.query.filter_by(
        id=opportunity_id,
        admin_id=current_user.id
    ).first_or_404()

    db.session.delete(opportunity)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Opportunity deleted successfully.",
        "id": opportunity_id
    })


def serialize_opportunity(opportunity):
    return {
        "id": opportunity.id,
        "name": opportunity.name,
        "duration": opportunity.duration,
        "start_date": opportunity.start_date,
        "description": opportunity.description,
        "skills": opportunity.skills,
        "category": opportunity.category,
        "future_opportunities": opportunity.future_opportunities,
        "maximum_applicants": opportunity.maximum_applicants
    }


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)