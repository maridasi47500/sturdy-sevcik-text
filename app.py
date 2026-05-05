# app.py
from flask import Flask, request, redirect, url_for, render_template
from flask_sqlalchemy import SQLAlchemy
import os

app = Flask(__name__)

# Config basique
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sevcik.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Dossier d’upload local
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db = SQLAlchemy(app)

# Table d’association Example <-> Notation
example_notation = db.Table(
    'example_notation',
    db.Column('example_id', db.Integer, db.ForeignKey('example.id'), primary_key=True),
    db.Column('notation_id', db.Integer, db.ForeignKey('notation.id'), primary_key=True)
)

class SevcikText(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    opus_number = db.Column(db.Integer, nullable=False)
    part_number = db.Column(db.Integer, nullable=False)
    title_number = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(255), nullable=True)
    content_lilypond = db.Column(db.Text, nullable=False)

    examples = db.relationship('Example', backref='sevcik_text', lazy=True)

class Example(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.Integer, nullable=False)
    content_lilypond = db.Column(db.Text, nullable=False)

    # FK vers SevcikText
    sevcik_text_id = db.Column(db.Integer, db.ForeignKey('sevcik_text.id'), nullable=False)

    # Chemin local de la vidéo (optionnel)
    video_path = db.Column(db.String(512), nullable=True)

    # Many-to-many avec Notation
    notations = db.relationship(
        'Notation',
        secondary=example_notation,
        backref=db.backref('examples', lazy='dynamic')
    )

class Notation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(50), nullable=False)      # ex: &#119210;
    meaning = db.Column(db.String(255), nullable=False)    # ex: downbow
@app.route('/', methods=['GET', 'POST'])
def hello():
    text = SevcikText.query.all()
    return render_template('hello.html', text=text)
@app.route('/sevcik/new', methods=['GET', 'POST'])
def create_sevcik_text():
    if request.method == 'POST':
        opus = int(request.form['opus_number'])
        part = int(request.form['part_number'])
        title_number = int(request.form['title_number'])
        title = request.form.get('title') or None
        content = request.form['content_lilypond']

        text = SevcikText(
            opus_number=opus,
            part_number=part,
            title_number=title_number,
            title=title,
            content_lilypond=content
        )
        db.session.add(text)
        db.session.commit()
        return redirect(url_for('show_sevcik_text', text_id=text.id))

    return render_template('sevcik_new.html')

from werkzeug.utils import secure_filename

@app.route('/example/new/<int:text_id>', methods=['GET', 'POST'])
def create_example(text_id):
    sevcik_text = SevcikText.query.get_or_404(text_id)

    if request.method == 'POST':
        number = int(request.form['number'])
        content = request.form['content_lilypond']

        example = Example(
            number=number,
            content_lilypond=content,
            sevcik_text=sevcik_text
        )

        # Upload vidéo (optionnel)
        file = request.files.get('video')
        if file and file.filename:
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            example.video_path = filepath

        # Lier des notations (par ex. liste d’IDs envoyée par le formulaire)
        notation_ids = request.form.getlist('notation_ids')  # ex: ['1', '3', '5']
        if notation_ids:
            notations = Notation.query.filter(Notation.id.in_(notation_ids)).all()
            example.notations.extend(notations)

        db.session.add(example)
        db.session.commit()
        return redirect(url_for('show_example', text_id=text_id, example_id=example.id))

    all_notations = Notation.query.all()

    return render_template('example_new.html', sevcik_text=sevcik_text, notations=all_notations)
@app.route('/sevcik/<int:text_id>')
def show_sevcik_text(text_id):
    text = SevcikText.query.get_or_404(text_id)
    return render_template('sevcik_show.html', text=text)
@app.route('/sevcik/show/<int:text_id>/example/<int:example_id>')
def show_example(text_id, example_id):
    text = SevcikText.query.get_or_404(text_id)
    example = Example.query.get_or_404(example_id)
    return render_template('sevcik_show_example.html', text=text, example=example)



if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)

