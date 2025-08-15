# ai_generator.py - Pokročilý AI modul pro generování tetování
import openai
import requests
import base64
import io
from PIL import Image, ImageEnhance, ImageFilter
import numpy as np
import cv2
import torch
import os
from dotenv import load_dotenv

load_dotenv()

class TattooAIGenerator:
    """Hlavní třída pro generování tetování pomocí různých AI modelů"""
    
    def __init__(self):
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        self.stable_diffusion_pipe = None
        self.style_prompts = self._load_style_prompts()
        self.tattoo_enhancer = TattooImageEnhancer()
        
        # Nastavení OpenAI
        if self.openai_api_key:
            openai.api_key = self.openai_api_key
        
    def _load_style_prompts(self):
        """Načtení optimalizovaných promptů pro různé styly tetování"""
        return {
            "traditional": "traditional american tattoo style, bold outlines, solid colors, classic imagery, old school",
            "realistic": "photorealistic tattoo, high detail, 3D effect, lifelike shading, realistic rendering",
            "minimalist": "minimalist tattoo, simple lines, clean design, negative space, geometric simplicity",
            "tribal": "tribal tattoo style, bold black patterns, geometric shapes, cultural motifs, polynesian inspired",
            "japanese": "traditional japanese tattoo style, irezumi, bold colors, wind bars, waves, koi fish, dragons",
            "geometric": "geometric tattoo design, mathematical patterns, symmetrical shapes, sacred geometry",
            "watercolor": "watercolor tattoo style, splash effects, vibrant colors, artistic brushstrokes, paint splatters",
            "blackwork": "blackwork tattoo style, solid black ink, high contrast, graphic design, bold silhouettes"
        }

    def enhance_prompt(self, user_prompt, style):
        """Vylepšení uživatelského promptu pro lepší výsledky"""
        style_prompt = self.style_prompts.get(style, "")
        
        # Základní template pro tetování
        base_template = "tattoo design, {style_prompt}, {user_prompt}, black ink on white background, high contrast, clean lines, professional tattoo art, no background, isolated design, suitable for skin"
        
        # Negativní prompt pro vyhnutí se nežádoucím prvkům
        negative_elements = "blurry, low quality, watermark, text, signature, realistic skin, photograph, 3d render, cartoon, anime, nsfw, inappropriate"
        
        enhanced_prompt = base_template.format(
            style_prompt=style_prompt,
            user_prompt=user_prompt
        )
        
        return {
            "positive": enhanced_prompt,
            "negative": negative_elements
        }

    def generate_with_openai(self, prompt, style="traditional", size="512x512"):
        """Generování tetování pomocí OpenAI DALL-E"""
        if not self.openai_api_key:
            return {
                "success": False,
                "error": "OpenAI API klíč není nastaven"
            }
        
        enhanced = self.enhance_prompt(prompt, style)
        
        try:
            response = openai.Image.create(
                prompt=enhanced["positive"][:1000],  # OpenAI má limit délky promptu
                n=1,
                size=size,
                response_format="url"
            )
            
            # Získání URL obrázku
            image_url = response['data'][0]['url']
            
            # Stažení obrázku pro post-processing
            img_response = requests.get(image_url)
            image = Image.open(io.BytesIO(img_response.content))
            
            # Post-processing pro lepší kvalitu tetování
            enhanced_image = self.tattoo_enhancer.enhance_tattoo_image(image)
            
            return {
                "success": True,
                "image": enhanced_image,
                "image_url": image_url,
                "prompt_used": enhanced["positive"],
                "model": "openai-dalle"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"OpenAI API chyba: {str(e)}"
            }

    def generate_with_stable_diffusion(self, prompt, style="traditional", steps=20, guidance_scale=7.5):
        """Generování tetování pomocí Stable Diffusion (lokální model)"""
        try:
            # Import zde pro avoiding dependency issues
            from diffusers import StableDiffusionPipeline, DPMSolverMultistepScheduler
            
            if not self.stable_diffusion_pipe:
                # Načtení modelu při prvním použití
                model_id = "runwayml/stable-diffusion-v1-5"
                self.stable_diffusion_pipe = StableDiffusionPipeline.from_pretrained(
                    model_id,
                    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                    safety_checker=None,
                    requires_safety_checker=False
                )
                
                if torch.cuda.is_available():
                    self.stable_diffusion_pipe = self.stable_diffusion_pipe.to("cuda")
                
                # Optimalizace pro rychlost
                self.stable_diffusion_pipe.scheduler = DPMSolverMultistepScheduler.from_config(
                    self.stable_diffusion_pipe.scheduler.config
                )
            
            enhanced = self.enhance_prompt(prompt, style)
            
            # Generování obrázku
            with torch.autocast("cuda" if torch.cuda.is_available() else "cpu"):
                result = self.stable_diffusion_pipe(
                    prompt=enhanced["positive"],
                    negative_prompt=enhanced["negative"],
                    num_inference_steps=steps,
                    guidance_scale=guidance_scale,
                    width=512,
                    height=512
                )
            
            image = result.images[0]
            
            # Post-processing
            enhanced_image = self.tattoo_enhancer.enhance_tattoo_image(image)
            
            return {
                "success": True,
                "image": enhanced_image,
                "prompt_used": enhanced["positive"],
                "model": "stable-diffusion"
            }
            
        except ImportError:
            return {
                "success": False,
                "error": "Stable Diffusion závislosti nejsou nainstalovány"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Stable Diffusion chyba: {str(e)}"
            }

    def generate_demo_tattoo(self, prompt, style="traditional"):
        """Demo generování tetování (pro testování bez AI modelů)"""
        enhanced = self.enhance_prompt(prompt, style)
        
        # Simulace AI generování s placeholder obrázky
        demo_images = [
            "https://picsum.photos/512/512?random=1",
            "https://picsum.photos/512/512?random=2",
            "https://picsum.photos/512/512?random=3",
            "https://picsum.photos/512/512?random=4",
            "https://picsum.photos/512/512?random=5",
            "https://picsum.photos/512/512?random=6",
            "https://picsum.photos/512/512?random=7",
            "https://picsum.photos/512/512?random=8"
        ]
        
        # Výběr obrázku na základě hash promptu a stylu
        selection_hash = hash(prompt + style) % len(demo_images)
        selected_image = demo_images[selection_hash]
        
        return {
            "success": True,
            "image_url": selected_image,
            "prompt_used": enhanced["positive"],
            "model": "demo",
            "style": style
        }

    def generate_variations(self, base_prompt, style, count=3):
        """Generování variací existujícího návrhu"""
        variations = []
        
        # Variace promptu
        variation_modifiers = [
            "with more detail",
            "simplified version",
            "with additional elements",
            "different perspective",
            "larger scale"
        ]
        
        for i in range(min(count, len(variation_modifiers))):
            modified_prompt = f"{base_prompt}, {variation_modifiers[i]}"
            
            # Použití demo generování pro variace
            result = self.generate_demo_tattoo(modified_prompt, style)
            if result["success"]:
                variations.append({
                    "variation_id": i + 1,
                    "prompt": modified_prompt,
                    "image_url": result["image_url"],
                    "modifier": variation_modifiers[i]
                })
        
        return {
            "success": True,
            "variations": variations,
            "original_prompt": base_prompt
        }

class TattooImageEnhancer:
    """Třída pro vylepšování a úpravu obrázků tetování"""
    
    def enhance_tattoo_image(self, image):
        """Hlavní metoda pro vylepšení obrázku tetování"""
        if isinstance(image, str):
            # Pokud je vstup URL, stáhneme obrázek
            response = requests.get(image)
            image = Image.open(io.BytesIO(response.content))
        
        # Převod na numpy array pro OpenCV operace
        img_array = np.array(image.convert('RGB'))
        
        # Řada vylepšení specifických pro tetování
        enhanced = self._increase_contrast(img_array)
        enhanced = self._sharpen_lines(enhanced)
        enhanced = self._optimize_for_tattoo(enhanced)
        
        # Převod zpět na PIL Image
        return Image.fromarray(enhanced)
    
    def _increase_contrast(self, img_array):
        """Zvýšení kontrastu pro lepší viditelnost linií"""
        try:
            # CLAHE (Contrast Limited Adaptive Histogram Equalization)
            lab = cv2.cvtColor(img_array, cv2.COLOR_RGB2LAB)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            lab[:,:,0] = clahe.apply(lab[:,:,0])
            enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
            return enhanced
        except:
            # Fallback na jednoduchou úpravu kontrastu
            enhanced = cv2.convertScaleAbs(img_array, alpha=1.2, beta=10)
            return enhanced
    
    def _sharpen_lines(self, img_array):
        """Zostření linií tetování"""
        kernel = np.array([[-1,-1,-1],
                          [-1, 9,-1],
                          [-1,-1,-1]], dtype=np.float32)
        sharpened = cv2.filter2D(img_array, -1, kernel)
        return np.clip(sharpened, 0, 255).astype(np.uint8)
    
    def _optimize_for_tattoo(self, img_array):
        """Optimalizace pro použití jako tetování"""
        # Převod na grayscale pro analýzu
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        
        # Zvýšení kontrastu černých linií
        # Prahování pro identifikaci tmavých oblastí
        _, binary = cv2.threshold(gray, 128, 255, cv2.THRESH_BINARY)
        
        # Posílení černých oblastí
        result = img_array.copy()
        dark_mask = gray < 128
        result[dark_mask] = result[dark_mask] * 0.8  # Ztmavení
        
        return np.clip(result, 0, 255).astype(np.uint8)
    
    def create_stencil_version(self, image):
        """Vytvoření stencil verze tetování (pouze obrysy)"""
        if isinstance(image, str):
            response = requests.get(image)
            image = Image.open(io.BytesIO(response.content))
        
        img_array = np.array(image.convert('RGB'))
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        
        # Detekce hran pro stencil
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        
        # Vytvoření bílého pozadí s černými liniemi
        stencil = np.ones_like(img_array) * 255
        stencil[edges > 0] = [0, 0, 0]
        
        return Image.fromarray(stencil.astype(np.uint8))

class TattooStyleClassifier:
    """Třída pro klasifikaci a analýzu stylů tetování"""
    
    def __init__(self):
        self.style_keywords = {
            "traditional": ["rose", "anchor", "heart", "skull", "eagle", "pin-up"],
            "realistic": ["portrait", "face", "animal", "eye", "realistic", "photo"],
            "minimalist": ["line", "simple", "geometric", "dot", "minimal", "clean"],
            "tribal": ["tribal", "pattern", "black", "bold", "polynesian", "maori"],
            "japanese": ["dragon", "koi", "cherry", "wave", "samurai", "geisha"],
            "geometric": ["triangle", "circle", "mandala", "sacred", "pattern", "symmetry"],
            "watercolor": ["color", "splash", "paint", "watercolor", "bright", "artistic"],
            "blackwork": ["black", "solid", "graphic", "silhouette", "bold", "dark"]
        }
    
    def analyze_prompt(self, prompt):
        """Analýza promptu pro doporučení stylu"""
        prompt_lower = prompt.lower()
        style_scores = {}
        
        for style, keywords in self.style_keywords.items():
            score = sum(1 for keyword in keywords if keyword in prompt_lower)
            if score > 0:
                style_scores[style] = score
        
        if style_scores:
            recommended_style = max(style_scores, key=style_scores.get)
            confidence = style_scores[recommended_style] / len(self.style_keywords[recommended_style])
        else:
            recommended_style = "traditional"
            confidence = 0.0
        
        return {
            "recommended_style": recommended_style,
            "confidence": confidence,
            "all_scores": style_scores,
            "explanation": f"Doporučený styl '{recommended_style}' na základě klíčových slov v popisu"
        }
    
    def get_style_suggestions(self, style):
        """Získání návrhů pro daný styl"""
        suggestions = {
            "traditional": [
                "růže s trny",
                "kotva s lanem", 
                "srdce s bannery",
                "lebka s růžemi",
                "orel s křídly"
            ],
            "realistic": [
                "portrét člověka",
                "oko s detaily",
                "zvíře v prirodzeném prostředí",
                "květina s rosou",
                "krajina s horami"
            ],
            "minimalist": [
                "jednoduchá geometrická linie",
                "malý symbol nekonečna",
                "tři tečky",
                "tenká šipka",
                "kruh s linií"
            ],
            "tribal": [
                "polynéský vzor",
                "spirálový design",
                "geometrické tvary",
                "šipky a linie",
                "kmenové symboly"
            ],
            "japanese": [
                "drak mezi cloudy",
                "koi fish v vlnách",
                "sakura větvička",
                "japonská maska",
                "chrám s horami"
            ],
            "geometric": [
                "mandala kruh",
                "sacred geometry",
                "hexagon pattern",
                "triangl kompozice",
                "flower of life"
            ],
            "watercolor": [
                "motýl s barvami",
                "květiny s splash efektem",
                "barevný pták",
                "abstraktní barvy",
                "galaxy efekt"
            ],
            "blackwork": [
                "silhouette zvířete",
                "bold geometric pattern",
                "solid black design",
                "graphic illustration",
                "dark artistic piece"
            ]
        }
        
        return suggestions.get(style, ["základní návrh tetování"])

# Hlavní funkce pro export
def create_tattoo_generator():
    """Factory funkce pro vytvoření generátoru tetování"""
    return TattooAIGenerator()

def enhance_image(image_input):
    """Standalone funkce pro vylepšení obrázku"""
    enhancer = TattooImageEnhancer()
    return enhancer.enhance_tattoo_image(image_input)

def classify_style(prompt):
    """Standalone funkce pro klasifikaci stylu"""
    classifier = TattooStyleClassifier()
    return classifier.analyze_prompt(prompt)

# Testování modulu
if __name__ == "__main__":
    print("🎨 TATTOO AI GENERATOR - TESTOVÁNÍ")
    print("=" * 50)
    
    # Inicializace generátoru
    generator = TattooAIGenerator()
    classifier = TattooStyleClassifier()
    
    # Test prompty
    test_prompts = [
        ("drak s růžemi", "japanese"),
        ("geometrické mandala", "geometric"),
        ("vlk ve lese", "realistic"),
        ("jednoduchý symbol nekonečna", "minimalist"),
        ("růže s trny", "traditional")
    ]
    
    print("\\n🧪 TESTOVÁNÍ GENEROVÁNÍ:")
    for prompt, style in test_prompts:
        print(f"\\n📝 Prompt: {prompt}")
        print(f"🎯 Styl: {style}")
        
        # Test demo generování
        result = generator.generate_demo_tattoo(prompt, style)
        if result["success"]:
            print(f"✅ Demo URL: {result['image_url'][:50]}...")
            print(f"🔧 Enhanced prompt: {result['prompt_used'][:100]}...")
        
        # Test analýzy stylu
        analysis = classifier.analyze_prompt(prompt)
        print(f"🤖 Doporučený styl: {analysis['recommended_style']} (confidence: {analysis['confidence']:.2f})")
    
    print("\\n✨ TESTOVÁNÍ DOKONČENO!")