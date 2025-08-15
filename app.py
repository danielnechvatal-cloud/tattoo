# app.py - Hlavní backend aplikace pro návrhy tetování
from flask import Flask, request, jsonify, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import os
import base64
import io
from PIL import Image
import requests
import json
import uuid
from datetime import datetime
from dotenv import load_dotenv

# Načtení environment proměnných
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-here')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///tattoo_app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['OPENAI_API_KEY'] = os.getenv('OPENAI_API_KEY')

# Povolení CORS pro frontend
CORS(app)

# Inicializace databáze
db = SQLAlchemy(app)

# Databázové modely
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    designs = db.relationship('TattooDesign', backref='user', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'created_at': self.created_at.isoformat()
        }

class TattooDesign(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    prompt = db.Column(db.Text, nullable=False)
    style = db.Column(db.String(50), nullable=False)
    image_url = db.Column(db.String(255), nullable=True)
    image_data = db.Column(db.LargeBinary, nullable=True)
    is_favorite = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'prompt': self.prompt,
            'style': self.style,
            'image_url': self.image_url,
            'is_favorite': self.is_favorite,
            'created_at': self.created_at.isoformat()
        }

class AIModel:
    """Třída pro práci s AI modely pro generování tetování"""
    
    @staticmethod
    def enhance_prompt(prompt, style):
        """Vylepšení promptu pro lepší výsledky tetování"""
        style_prompts = {
            "traditional": "traditional american tattoo style, bold outlines, solid colors, classic imagery",
            "realistic": "photorealistic tattoo, high detail, 3D effect, lifelike shading",
            "minimalist": "minimalist tattoo, simple lines, clean design, negative space",
            "tribal": "tribal tattoo style, bold black patterns, geometric shapes, cultural motifs",
            "japanese": "traditional japanese tattoo style, irezumi, bold colors, wind bars, waves",
            "geometric": "geometric tattoo design, mathematical patterns, symmetrical shapes",
            "watercolor": "watercolor tattoo style, splash effects, vibrant colors, artistic brushstrokes",
            "blackwork": "blackwork tattoo style, solid black ink, high contrast, graphic design"
        }
        
        style_prompt = style_prompts.get(style, "traditional tattoo style")
        enhanced_prompt = f"tattoo design, {style_prompt}, {prompt}, black ink on white background, high contrast, clean lines, professional tattoo art, no background, isolated design"
        
        return enhanced_prompt
    
    @staticmethod
    def generate_tattoo_demo(prompt, style="traditional"):
        """Demo generování tetování (bez skutečného AI)"""
        enhanced_prompt = AIModel.enhance_prompt(prompt, style)
        
        # Pro demo použijeme placeholder obrázek
        # V produkci by zde byl skutečný AI model
        demo_urls = [
            "https://picsum.photos/512/512?random=1",
            "https://picsum.photos/512/512?random=2", 
            "https://picsum.photos/512/512?random=3",
            "https://picsum.photos/512/512?random=4",
            "https://picsum.photos/512/512?random=5"
        ]
        
        # Vybrat URL na základě hash promptu
        url_index = hash(prompt + style) % len(demo_urls)
        demo_url = demo_urls[url_index]
        
        return {
            "success": True,
            "image_url": demo_url,
            "prompt_used": enhanced_prompt,
            "model": "demo"
        }

# API endpoints
@app.route('/api/register', methods=['POST'])
def register_user():
    """Registrace nového uživatele"""
    data = request.get_json()
    
    if not data or 'username' not in data or 'email' not in data:
        return jsonify({"success": False, "error": "Chybí povinné údaje"}), 400
    
    try:
        # Kontrola existence uživatele
        existing_user = User.query.filter(
            (User.username == data['username']) | (User.email == data['email'])
        ).first()
        
        if existing_user:
            return jsonify({"success": False, "error": "Uživatel již existuje"}), 400
        
        user = User(
            username=data['username'],
            email=data['email']
        )
        db.session.add(user)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": "Uživatel úspěšně registrován",
            "user": user.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/login', methods=['POST'])
def login_user():
    """Přihlášení uživatele"""
    data = request.get_json()
    
    if not data or 'username' not in data:
        return jsonify({"success": False, "error": "Chybí uživatelské jméno"}), 400
    
    user = User.query.filter_by(username=data['username']).first()
    if user:
        return jsonify({
            "success": True,
            "user": user.to_dict()
        })
    else:
        return jsonify({"success": False, "error": "Uživatel nenalezen"}), 404

@app.route('/api/generate-tattoo', methods=['POST'])
def generate_tattoo():
    """Generování návrhu tetování pomocí AI"""
    data = request.get_json()
    
    if not data:
        return jsonify({"success": False, "error": "Chybí data"}), 400
    
    prompt = data.get('prompt', '').strip()
    style = data.get('style', 'traditional')
    user_id = data.get('user_id', 1)  # Default user pro demo
    ai_model = data.get('ai_model', 'demo')
    
    if not prompt:
        return jsonify({"success": False, "error": "Prompt je povinný"}), 400
    
    try:
        # Generování podle vybraného modelu
        if ai_model == 'demo':
            result = AIModel.generate_tattoo_demo(prompt, style)
        else:
            # Zde by byla integrace s OpenAI nebo Stable Diffusion
            result = AIModel.generate_tattoo_demo(prompt, style)
        
        if result['success']:
            # Uložení do databáze
            design = TattooDesign(
                user_id=user_id,
                prompt=prompt,
                style=style,
                image_url=result['image_url']
            )
            db.session.add(design)
            db.session.commit()
            
            return jsonify({
                "success": True,
                "design": design.to_dict(),
                "prompt_used": result['prompt_used']
            })
        else:
            return jsonify(result), 500
            
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/user-designs/<int:user_id>', methods=['GET'])
def get_user_designs(user_id):
    """Získání všech návrhů uživatele"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        favorites_only = request.args.get('favorites', 'false').lower() == 'true'
        
        query = TattooDesign.query.filter_by(user_id=user_id)
        
        if favorites_only:
            query = query.filter_by(is_favorite=True)
        
        designs = query.order_by(TattooDesign.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            "success": True,
            "designs": [design.to_dict() for design in designs.items],
            "pagination": {
                "page": page,
                "pages": designs.pages,
                "per_page": per_page,
                "total": designs.total,
                "has_next": designs.has_next,
                "has_prev": designs.has_prev
            }
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/design/<design_id>', methods=['GET'])
def get_design(design_id):
    """Získání konkrétního návrhu"""
    try:
        design = TattooDesign.query.get(design_id)
        if design:
            return jsonify({
                "success": True,
                "design": design.to_dict()
            })
        else:
            return jsonify({"success": False, "error": "Design nenalezen"}), 404
            
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/favorite-design', methods=['POST'])
def toggle_favorite():
    """Přidání/odebrání z oblíbených"""
    data = request.get_json()
    
    if not data or 'design_id' not in data:
        return jsonify({"success": False, "error": "Chybí ID návrhu"}), 400
    
    try:
        design_id = data['design_id']
        design = TattooDesign.query.get(design_id)
        
        if design:
            design.is_favorite = not design.is_favorite
            db.session.commit()
            
            return jsonify({
                "success": True,
                "is_favorite": design.is_favorite,
                "design": design.to_dict()
            })
        else:
            return jsonify({"success": False, "error": "Design nenalezen"}), 404
            
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/delete-design/<design_id>', methods=['DELETE'])
def delete_design(design_id):
    """Smazání návrhu"""
    try:
        design = TattooDesign.query.get(design_id)
        if design:
            db.session.delete(design)
            db.session.commit()
            return jsonify({"success": True, "message": "Návrh smazán"})
        else:
            return jsonify({"success": False, "error": "Design nenalezen"}), 404
            
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/styles', methods=['GET'])
def get_tattoo_styles():
    """Seznam dostupných stylů tetování"""
    styles = [
        {
            "id": "traditional",
            "name": "Tradiční",
            "description": "Klasický americký styl s tučnými liniemi",
            "example_keywords": ["růže", "kotva", "srdce", "lebka"]
        },
        {
            "id": "realistic",
            "name": "Realistický", 
            "description": "Fotorealistické návrhy s detailním stínováním",
            "example_keywords": ["portrét", "zvíře", "krajina", "oko"]
        },
        {
            "id": "minimalist",
            "name": "Minimalistický",
            "description": "Jednoduché, čisté linie",
            "example_keywords": ["symbol", "geometric", "linie", "tečka"]
        },
        {
            "id": "tribal",
            "name": "Tribal",
            "description": "Kmenové vzory a geometrické tvary",
            "example_keywords": ["vzor", "spirála", "šipka", "symbol"]
        },
        {
            "id": "japanese",
            "name": "Japonský",
            "description": "Tradiční japonský styl irezumi",
            "example_keywords": ["drak", "koi", "sakura", "vlny"]
        },
        {
            "id": "geometric",
            "name": "Geometrický",
            "description": "Matematické vzory a symetrie",
            "example_keywords": ["mandala", "trojúhelník", "kruh", "polygon"]
        },
        {
            "id": "watercolor",
            "name": "Akvarelový",
            "description": "Barevné efekty a splash technika",
            "example_keywords": ["barva", "splash", "štětec", "gradient"]
        },
        {
            "id": "blackwork",
            "name": "Blackwork",
            "description": "Černá grafika s vysokým kontrastem",
            "example_keywords": ["černá", "grafika", "kontrast", "solid"]
        }
    ]
    
    return jsonify({"success": True, "styles": styles})

@app.route('/api/search-designs', methods=['GET'])
def search_designs():
    """Vyhledávání v návrzích"""
    try:
        query = request.args.get('q', '').strip()
        user_id = request.args.get('user_id', type=int)
        style = request.args.get('style', '')
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        designs_query = TattooDesign.query
        
        if user_id:
            designs_query = designs_query.filter_by(user_id=user_id)
        
        if query:
            designs_query = designs_query.filter(TattooDesign.prompt.contains(query))
        
        if style:
            designs_query = designs_query.filter_by(style=style)
        
        designs = designs_query.order_by(TattooDesign.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            "success": True,
            "designs": [design.to_dict() for design in designs.items],
            "pagination": {
                "page": page,
                "pages": designs.pages,
                "total": designs.total
            },
            "query": query
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/stats/<int:user_id>', methods=['GET'])
def get_user_stats(user_id):
    """Statistiky uživatele"""
    try:
        total_designs = TattooDesign.query.filter_by(user_id=user_id).count()
        favorite_designs = TattooDesign.query.filter_by(user_id=user_id, is_favorite=True).count()
        
        # Nejoblíbenější styl
        styles = db.session.query(
            TattooDesign.style,
            db.func.count(TattooDesign.style).label('count')
        ).filter_by(user_id=user_id).group_by(TattooDesign.style).all()
        
        most_used_style = max(styles, key=lambda x: x.count) if styles else None
        
        return jsonify({
            "success": True,
            "stats": {
                "total_designs": total_designs,
                "favorite_designs": favorite_designs,
                "most_used_style": most_used_style.style if most_used_style else None,
                "styles_breakdown": [{"style": s.style, "count": s.count} for s in styles]
            }
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Kontrola stavu aplikace"""
    try:
        # Testování databázového připojení
        db.session.execute('SELECT 1')
        
        return jsonify({
            "status": "OK",
            "message": "Tattoo Design API běží správně",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "database": "connected"
        })
    except Exception as e:
        return jsonify({
            "status": "ERROR", 
            "message": f"Chyba databáze: {str(e)}",
            "timestamp": datetime.utcnow().isoformat()
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({"success": False, "error": "Endpoint nenalezen"}), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return jsonify({"success": False, "error": "Interní chyba serveru"}), 500

# Inicializace databáze
with app.app_context():
    db.create_all()
    
    # Vytvoření demo uživatele pokud neexistuje
    demo_user = User.query.filter_by(username='demo').first()
    if not demo_user:
        demo_user = User(username='demo', email='demo@tattoo-app.com')
        db.session.add(demo_user)
        db.session.commit()
        print("✅ Demo uživatel vytvořen")

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    print("🚀 Spouštění Tattoo Design API...")
    print(f"📡 Port: {port}")
    print(f"🔧 Debug: {debug}")

# Python závislosti
pip install flask sqlalchemy opencv-python mediapipe
pip install tensorflow transformers diffusers
pip install pillow numpy requests

# React Native
npm install -g react-native-cli
npm install react-navigation react-native-camera

    
    app.run(host='0.0.0.0', port=port, debug=debug)