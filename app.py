import os
from flask import Flask, render_template, redirect, url_for
from flask_login import current_user
from config import Config
from models import db
from flask_login import LoginManager

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    from models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Initialize Blueprints
    from routes.auth import auth_bp
    from routes.seeker import seeker_bp
    from routes.recruiter import recruiter_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(seeker_bp)
    app.register_blueprint(recruiter_bp)

    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.role == 'seeker':
                return redirect(url_for('seeker.dashboard'))
            elif current_user.role == 'recruiter':
                return redirect(url_for('recruiter.dashboard'))
        return render_template('index.html')

    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        # Create database tables if they don't exist
        db.create_all()
    app.run(debug=True, port=5000)
