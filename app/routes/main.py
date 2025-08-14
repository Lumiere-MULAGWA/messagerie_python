from flask import Blueprint, render_template

bp = Blueprint('main', __name__)  # Nommez le blueprint 'main'

@bp.route('/')
def index():
    return render_template('index.html')