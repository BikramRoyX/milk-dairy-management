from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from extensions import bcrypt, db
from models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    required = ("full_name", "email", "password")
    if any(not str(data.get(key, "")).strip() for key in required):
        return jsonify({"error": "full_name, email and password are required"}), 400
    email = data["email"].strip().lower()
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409
    user = User(full_name=data["full_name"].strip(), email=email,
                password_hash=bcrypt.generate_password_hash(data["password"]).decode("utf-8"),
                role="customer", phone=data.get("phone"), address=data.get("address"), area=data.get("area"))
    db.session.add(user)
    db.session.commit()
    return jsonify({"id": user.id, "email": user.email, "role": user.role}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(email=str(data.get("email", "")).strip().lower(), is_active=True).first()
    if not user or not bcrypt.check_password_hash(user.password_hash, str(data.get("password", ""))):
        return jsonify({"error": "Invalid email or password"}), 401
    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return jsonify({"access_token": token, "user": {"id": user.id, "name": user.full_name, "email": user.email, "role": user.role}})


@auth_bp.get("/me")
@jwt_required()
def me():
    user = db.session.get(User, int(get_jwt_identity()))
    if not user or not user.is_active:
        return jsonify({"error": "User not found"}), 404
    return jsonify({"id": user.id, "full_name": user.full_name, "email": user.email, "role": user.role, "phone": user.phone, "address": user.address, "area": user.area})
