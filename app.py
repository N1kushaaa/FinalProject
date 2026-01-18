from flask import Flask, render_template, redirect, url_for, flash, request
from config import Config
from models import db, User, Car
from forms import RegistrationForm, LoginForm, CarForm
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, login_user, logout_user, login_required, current_user

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ROUTES

@app.route('/')
def home():
    query = Car.query

    min_year = request.args.get('min_year', type=int)
    max_year = request.args.get('max_year', type=int)
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)

    if min_year:
        query = query.filter(Car.year >= min_year)
    if max_year:
        query = query.filter(Car.year <= max_year)
    if min_price:
        query = query.filter(Car.price >= min_price)
    if max_price:
        query = query.filter(Car.price <= max_price)

    page = request.args.get('page', 1, type=int)
    cars = query.order_by(Car.id.desc()).paginate(page=page, per_page=6)

    return render_template('home.html', cars=cars,
                           min_year=min_year, max_year=max_year,
                           min_price=min_price, max_price=max_price)


@app.route('/car/<int:car_id>')
def car_detail(car_id):
    car = Car.query.get_or_404(car_id)
    return render_template('car_detail.html', car=car)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_pw = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        user = User(username=form.username.data, email=form.email.data, password=hashed_pw)
        db.session.add(user)
        db.session.commit()
        flash('Your account has been created!', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            login_user(user, remember=form.remember.data)
            return redirect(url_for('home'))
        else:
            flash('Login Unsuccessful. Check email and password', 'danger')
    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))


# CAR

@app.route('/add_car', methods=['GET', 'POST'])
@login_required
def add_car():
    form = CarForm()
    if form.validate_on_submit():
        car = Car(
            brand=form.brand.data,
            model=form.model.data,
            year=form.year.data,
            price=float(form.price.data),
            description=form.description.data,
            image_url=form.image_url.data if form.image_url.data else None,
            contact_number=form.contact_number.data if form.contact_number.data else None,
            user_id=current_user.id 
        )
        db.session.add(car)
        db.session.commit()
        flash('Car has been added!', 'success')
        return redirect(url_for('home'))
    return render_template('add_car.html', form=form)


@app.route('/edit_car/<int:car_id>', methods=['GET', 'POST'])
@login_required
def edit_car(car_id):
    car = Car.query.get_or_404(car_id)
   
    if car.user_id != current_user.id and not current_user.is_admin:
        flash('You do not have permission to edit this car.', 'danger')
        return redirect(url_for('home'))

    form = CarForm(obj=car)
    if form.validate_on_submit():
        car.brand = form.brand.data
        car.model = form.model.data
        car.year = form.year.data
        car.price = float(form.price.data)
        car.description = form.description.data
        car.image_url = form.image_url.data if form.image_url.data else car.image_url
        car.contact_number = form.contact_number.data if form.contact_number.data else car.contact_number
        db.session.commit()
        flash('Car updated successfully!', 'success')
        return redirect(url_for('car_detail', car_id=car.id))
    return render_template('add_car.html', form=form, edit=True)


@app.route('/delete_car/<int:car_id>', methods=['POST'])
@login_required
def delete_car(car_id):
    car = Car.query.get_or_404(car_id)
   
    if car.user_id != current_user.id and not current_user.is_admin:
        flash('You do not have permission to delete this car.', 'danger')
        return redirect(url_for('home'))

    db.session.delete(car)
    db.session.commit()
    flash('Car deleted successfully!', 'success')
    return redirect(url_for('home'))


@app.route('/admin')
@login_required
def admin():
    if not current_user.is_admin:
        flash('Access Denied!', 'danger')
        return redirect(url_for('home'))
    users = User.query.all()
    cars = Car.query.all()
    return render_template('admin.html', users=users, cars=cars)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
     
        if not User.query.filter_by(username="admin").first():
            hashed_pw = bcrypt.generate_password_hash("admin123").decode('utf-8')
            admin_user = User(
                username="admin",
                email="admin@cars.com",
                password=hashed_pw,
                is_admin=True
            )
            db.session.add(admin_user)
            db.session.commit()

    app.run(debug=True)
