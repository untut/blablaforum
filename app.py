# app.py

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.config['SECRET_KEY'] = 'secretkey123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'

db = SQLAlchemy(app)

# ---------------- LOGIN ----------------

login_manager = LoginManager()
login_manager.init_app(app)

login_manager.login_view = 'auth'
login_manager.login_message = "Пожалуйста, войдите в аккаунт"
login_manager.login_message_category = "warning"


# ---------------- MODELS ----------------

class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(300),
        nullable=False
    )

    posts = db.relationship(
        'Post',
        backref='author',
        lazy=True
    )

    comments = db.relationship(
        'Comment',
        backref='author',
        lazy=True
    )


class Post(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(
        db.String(200),
        nullable=False
    )

    content = db.Column(
        db.Text,
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    comments = db.relationship(
        'Comment',
        backref='post',
        lazy=True,
        cascade="all, delete"
    )


class Comment(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    text = db.Column(
        db.Text,
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id')
    )

    post_id = db.Column(
        db.Integer,
        db.ForeignKey('post.id'),
        nullable=False
    )


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ---------------- ROUTES ----------------

@app.route('/')
def index():
    return redirect(url_for('forum'))


@app.route('/forum')
def forum():

    posts = Post.query.order_by(Post.id.desc()).all()

    return render_template(
        'forum.html',
        posts=posts
    )


# ---------------- AUTH ----------------

@app.route('/auth', methods=['GET', 'POST'])
def auth():

    if request.method == 'POST':

        username = request.form['username'].strip()
        password = request.form['password'].strip()

        if not username or not password:

            flash('Заполните все поля!')

            return redirect(url_for('auth'))

        user = User.query.filter_by(
            username=username
        ).first()

        # ВХОД
        if user:

            if check_password_hash(
                user.password,
                password
            ):

                login_user(user)

                flash('Добро пожаловать!')

                return redirect(url_for('forum'))

            else:

                flash('Неверный пароль')

                return redirect(url_for('auth'))

        # РЕГИСТРАЦИЯ
        new_user = User(
            username=username,
            password=generate_password_hash(password)
        )

        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)

        flash('Аккаунт создан!')

        return redirect(url_for('forum'))

    return render_template('auth.html')


# ---------------- LOGOUT ----------------

@app.route('/logout')
@login_required
def logout():

    logout_user()

    flash('Вы вышли из аккаунта')

    return redirect(url_for('forum'))


# ---------------- CREATE POST ----------------

@app.route('/create', methods=['GET', 'POST'])
@login_required
def create():

    if request.method == 'POST':

        title = request.form['title'].strip()
        content = request.form['content'].strip()

        if not title or not content:

            flash('Заполните все поля!')

            return redirect(url_for('create'))

        post = Post(
            title=title,
            content=content,
            user_id=current_user.id
        )

        db.session.add(post)
        db.session.commit()

        flash('Пост опубликован!')

        return redirect(url_for('forum'))

    return render_template('create.html')


# ---------------- SINGLE POST ----------------

@app.route('/post/<int:post_id>', methods=['GET', 'POST'])
def post(post_id):

    post = Post.query.get_or_404(post_id)

    if request.method == 'POST':

        if not current_user.is_authenticated:

            flash('Войдите в аккаунт!')

            return redirect(url_for('auth'))

        text = request.form['text'].strip()

        if not text:

            flash('Комментарий пустой!')

            return redirect(
                url_for(
                    'post',
                    post_id=post.id
                )
            )

        comment = Comment(
            text=text,
            user_id=current_user.id,
            post_id=post.id
        )

        db.session.add(comment)
        db.session.commit()

        flash('Комментарий добавлен!')

        return redirect(
            url_for(
                'post',
                post_id=post.id
            )
        )

    return render_template(
        'post.html',
        post=post
    )


# ---------------- PROFILE ----------------

@app.route('/profile')
@login_required
def profile():

    user_posts = Post.query.filter_by(
        user_id=current_user.id
    ).order_by(Post.id.desc()).all()

    return render_template(
        'profile.html',
        username=current_user.username,
        posts=user_posts
    )


# ---------------- INIT DB ----------------

with app.app_context():

    db.create_all()

    if User.query.count() == 0:

        db.session.add(
            User(
                username="Пользователь001",
                password=generate_password_hash("123")
            )
        )

        db.session.add(
            User(
                username="Пользователь002",
                password=generate_password_hash("123")
            )
        )

        db.session.commit()

    if Post.query.count() == 0:

        db.session.add(
            Post(
                title="Добро пожаловать в форум",
                content="Это тестовый пост",
                user_id=1
            )
        )

        db.session.commit()


# ---------------- RUN ----------------

if __name__ == '__main__':
    app.run(debug=True)