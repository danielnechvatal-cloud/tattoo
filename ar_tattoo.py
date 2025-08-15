# ar_tattoo.py - Modul pro rozšířenou realitu a vyzkoušení tetování
import cv2
import numpy as np
import mediapipe as mp
from PIL import Image, ImageDraw
import math
import json
import os
from datetime import datetime

class ARTattooOverlay:
    """Třída pro překrytí tetování na tělo pomocí rozšířené reality"""
    
    def __init__(self):
        # Inicializace MediaPipe pro detekci těla a rukou
        self.mp_pose = mp.solutions.pose
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            smooth_landmarks=True,
            enable_segmentation=True,
            smooth_segmentation=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Kalibrace pro různé části těla
        self.body_parts_mapping = self._initialize_body_parts()
        
    def _initialize_body_parts(self):
        """Inicializace mapování částí těla pro umístění tetování"""
        return {
            'left_shoulder': {
                'landmarks': [11], 
                'size_factor': 0.15,
                'name': 'Levé rameno',
                'description': 'Klasické místo pro tetování'
            },
            'right_shoulder': {
                'landmarks': [12], 
                'size_factor': 0.15,
                'name': 'Pravé rameno',
                'description': 'Oblíbené místo pro první tetování'
            },
            'left_forearm': {
                'landmarks': [13, 15], 
                'size_factor': 0.12,
                'name': 'Levé předloktí',
                'description': 'Dlouhý design podél paže'
            },
            'right_forearm': {
                'landmarks': [14, 16], 
                'size_factor': 0.12,
                'name': 'Pravé předloktí',
                'description': 'Ideální pro detailní návrhy'
            },
            'chest': {
                'landmarks': [11, 12], 
                'size_factor': 0.20,
                'name': 'Hrudník',
                'description': 'Velké a výrazné tetování'
            },
            'left_wrist': {
                'landmarks': [15], 
                'size_factor': 0.08,
                'name': 'Levé zápěstí',
                'description': 'Malé a jemné tetování'
            },
            'right_wrist': {
                'landmarks': [16], 
                'size_factor': 0.08,
                'name': 'Pravé zápěstí',
                'description': 'Často viditelné místo'
            },
            'left_ankle': {
                'landmarks': [27], 
                'size_factor': 0.10,
                'name': 'Levý kotník',
                'description': 'Diskrétní umístění'
            },
            'right_ankle': {
                'landmarks': [28], 
                'size_factor': 0.10,
                'name': 'Pravý kotník',
                'description': 'Elegantní pozice'
            },
            'neck': {
                'landmarks': [0], 
                'size_factor': 0.12,
                'name': 'Krk',
                'description': 'Odvážné umístění'
            }
        }

    def detect_body_landmarks(self, image):
        """Detekce klíčových bodů těla na obrázku"""
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pose_results = self.pose.process(rgb_image)
        hands_results = self.hands.process(rgb_image)
        
        landmarks = {}
        
        if pose_results.pose_landmarks:
            landmarks['pose'] = pose_results.pose_landmarks
            landmarks['pose_world'] = pose_results.pose_world_landmarks
            landmarks['segmentation'] = pose_results.segmentation_mask
        
        if hands_results.multi_hand_landmarks:
            landmarks['hands'] = hands_results.multi_hand_landmarks
            landmarks['hands_info'] = hands_results.multi_handedness
        
        return landmarks

    def calculate_tattoo_position(self, landmarks, body_part, image_shape):
        """Výpočet pozice a velikosti tetování na dané části těla"""
        if 'pose' not in landmarks:
            return None
        
        pose_landmarks = landmarks['pose'].landmark
        h, w = image_shape[:2]
        
        if body_part not in self.body_parts_mapping:
            return None
        
        mapping = self.body_parts_mapping[body_part]
        landmark_indices = mapping['landmarks']
        size_factor = mapping['size_factor']
        
        if len(landmark_indices) == 1:
            # Jednoduchá pozice (např. rameno, zápěstí)
            landmark = pose_landmarks[landmark_indices[0]]
            
            # Kontrola viditelnosti landmark
            if landmark.visibility < 0.5:
                return None
            
            x = int(landmark.x * w)
            y = int(landmark.y * h)
            
            # Výpočet velikosti na základě vzdálenosti klíčových bodů
            shoulder_distance = self._calculate_shoulder_distance(pose_landmarks, w, h)
            if shoulder_distance is None:
                return None
                
            size = int(shoulder_distance * size_factor)
            
            return {
                'x': x,
                'y': y,
                'width': size,
                'height': size,
                'rotation': 0,
                'confidence': landmark.visibility
            }
        
        elif len(landmark_indices) == 2:
            # Pozice mezi dvěma body (např. předloktí, hrudník)
            landmark1 = pose_landmarks[landmark_indices[0]]
            landmark2 = pose_landmarks[landmark_indices[1]]
            
            # Kontrola viditelnosti obou landmarks
            if landmark1.visibility < 0.5 or landmark2.visibility < 0.5:
                return None
            
            x1, y1 = int(landmark1.x * w), int(landmark1.y * h)
            x2, y2 = int(landmark2.x * w), int(landmark2.y * h)
            
            # Střed mezi dvěma body
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2
            
            # Výpočet rotace na základě úhlu mezi body
            angle = math.atan2(y2 - y1, x2 - x1)
            rotation = math.degrees(angle)
            
            # Velikost na základě vzdálenosti mezi body
            distance = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
            size = int(distance * size_factor)
            
            confidence = min(landmark1.visibility, landmark2.visibility)
            
            return {
                'x': center_x,
                'y': center_y,
                'width': size,
                'height': size,
                'rotation': rotation,
                'confidence': confidence
            }
        
        return None

    def _calculate_shoulder_distance(self, pose_landmarks, w, h):
        """Výpočet vzdálenosti mezi rameny pro kalibraci velikosti"""
        try:
            left_shoulder = pose_landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER]
            right_shoulder = pose_landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER]
            
            if left_shoulder.visibility < 0.5 or right_shoulder.visibility < 0.5:
                return None
            
            x1, y1 = int(left_shoulder.x * w), int(left_shoulder.y * h)
            x2, y2 = int(right_shoulder.x * w), int(right_shoulder.y * h)
            
            return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        except:
            return None

    def apply_tattoo_overlay(self, image, tattoo_image, position_info, opacity=0.8):
        """Aplikace tetování na obrázek na zadané pozici"""
        if position_info is None:
            return image, False
        
        try:
            # Načtení tetování pokud je to URL
            if isinstance(tattoo_image, str):
                if tattoo_image.startswith('http'):
                    import requests
                    response = requests.get(tattoo_image)
                    tattoo_pil = Image.open(io.BytesIO(response.content))
                else:
                    tattoo_pil = Image.open(tattoo_image)
                tattoo_cv = cv2.cvtColor(np.array(tattoo_pil), cv2.COLOR_RGB2BGR)
            elif isinstance(tattoo_image, Image.Image):
                tattoo_cv = cv2.cvtColor(np.array(tattoo_image), cv2.COLOR_RGB2BGR)
            else:
                tattoo_cv = tattoo_image
            
            # Změna velikosti tetování
            tattoo_resized = cv2.resize(
                tattoo_cv, 
                (position_info['width'], position_info['height'])
            )
            
            # Rotace tetování
            if position_info['rotation'] != 0:
                center = (position_info['width'] // 2, position_info['height'] // 2)
                rotation_matrix = cv2.getRotationMatrix2D(center, position_info['rotation'], 1.0)
                tattoo_resized = cv2.warpAffine(
                    tattoo_resized, 
                    rotation_matrix, 
                    (position_info['width'], position_info['height']),
                    flags=cv2.INTER_LINEAR,
                    borderMode=cv2.BORDER_TRANSPARENT,
                    borderValue=(255, 255, 255)
                )
            
            # Výpočet pozice pro umístění
            x = position_info['x'] - position_info['width'] // 2
            y = position_info['y'] - position_info['height'] // 2
            
            # Oříznutí pokud tetování přesahuje hranice obrázku
            h, w = image.shape[:2]
            x = max(0, min(x, w - position_info['width']))
            y = max(0, min(y, h - position_info['height']))
            
            # Výpočet skutečné velikosti ROI
            roi_w = min(position_info['width'], w - x)
            roi_h = min(position_info['height'], h - y)
            
            if roi_w <= 0 or roi_h <= 0:
                return image, False
            
            # Oříznutí tetování na velikost ROI
            tattoo_final = tattoo_resized[:roi_h, :roi_w]
            
            # Oblast zájmu na původním obrázku
            roi = image[y:y+roi_h, x:x+roi_w]
            
            # Vytvoření masky pro transparentnost
            gray_tattoo = cv2.cvtColor(tattoo_final, cv2.COLOR_BGR2GRAY)
            _, mask = cv2.threshold(gray_tattoo, 240, 255, cv2.THRESH_BINARY_INV)
            mask_inv = cv2.bitwise_not(mask)
            
            # Aplikace masky a kombinace obrázků
            img_bg = cv2.bitwise_and(roi, roi, mask=mask_inv)
            tattoo_fg = cv2.bitwise_and(tattoo_final, tattoo_final, mask=mask)
            
            # Kombinace s průhledností
            combined = cv2.addWeighted(img_bg, 1, tattoo_fg, opacity, 0)
            
            # Vložení zpět do původního obrázku
            result = image.copy()
            result[y:y+roi_h, x:x+roi_w] = combined
            
            return result, True
            
        except Exception as e:
            print(f"Chyba při aplikaci tetování: {e}")
            return image, False

    def create_3d_effect(self, image, landmarks, tattoo_position):
        """Vytvoření 3D efektu tetování na základě hloubky"""
        if 'pose_world' not in landmarks or tattoo_position is None:
            return image
        
        try:
            # Použití world landmarks pro informace o hloubce
            world_landmarks = landmarks['pose_world'].landmark
            
            # Simulace stínování na základě pozice
            shadow_offset_x = 3
            shadow_offset_y = 3
            shadow_color = (30, 30, 30)  # Tmavě šedá
            
            # Vytvoření stínového efektu
            h, w = image.shape[:2]
            shadow_layer = np.zeros((h, w, 3), dtype=np.uint8)
            
            # Aplikace stínu
            shadow_x = tattoo_position['x'] + shadow_offset_x
            shadow_y = tattoo_position['y'] + shadow_offset_y
            
            # Kreslení stínu
            cv2.ellipse(shadow_layer, 
                       (shadow_x, shadow_y),
                       (tattoo_position['width']//2, tattoo_position['height']//2),
                       0, 0, 360, shadow_color, -1)
            
            # Rozmazání stínu
            shadow_blurred = cv2.GaussianBlur(shadow_layer, (15, 15), 0)
            
            # Kombinace se stínem
            result = cv2.addWeighted(image, 1.0, shadow_blurred, 0.2, 0)
            
            return result
            
        except Exception as e:
            print(f"Chyba při vytváření 3D efektu: {e}")
            return image

    def get_available_body_parts(self):
        """Získání seznamu dostupných částí těla"""
        return [(key, value['name'], value['description']) 
                for key, value in self.body_parts_mapping.items()]

class TattooARApp:
    """Hlavní aplikace pro AR tetování"""
    
    def __init__(self):
        self.ar_overlay = ARTattooOverlay()
        self.current_tattoo = None
        self.current_body_part = 'left_shoulder'
        self.camera_running = False
        self.settings = {
            'opacity': 0.8,
            'enable_3d': True,
            'auto_size': True,
            'show_landmarks': False
        }
        
    def load_tattoo_design(self, tattoo_path):
        """Načtení návrhu tetování"""
        try:
            if tattoo_path.startswith('http'):
                # URL obrázku
                import requests
                response = requests.get(tattoo_path)
                self.current_tattoo = cv2.imdecode(
                    np.frombuffer(response.content, np.uint8), 
                    cv2.IMREAD_COLOR
                )
            else:
                # Lokální soubor
                self.current_tattoo = cv2.imread(tattoo_path)
            
            if self.current_tattoo is not None:
                print(f"✅ Tetování načteno: {tattoo_path}")
                return True
            else:
                print(f"❌ Nelze načíst tetování: {tattoo_path}")
                return False
                
        except Exception as e:
            print(f"❌ Chyba při načítání tetování: {e}")
            return False
    
    def set_body_part(self, body_part):
        """Nastavení části těla pro umístění tetování"""
        if body_part in self.ar_overlay.body_parts_mapping:
            self.current_body_part = body_part
            part_info = self.ar_overlay.body_parts_mapping[body_part]
            print(f"🎯 Změněno na: {part_info['name']} - {part_info['description']}")
            return True
        else:
            print(f"❌ Neznámá část těla: {body_part}")
            return False
    
    def update_settings(self, **kwargs):
        """Aktualizace nastavení aplikace"""
        for key, value in kwargs.items():
            if key in self.settings:
                self.settings[key] = value
                print(f"⚙️ {key} = {value}")
    
    def start_camera_preview(self, camera_index=0):
        """Spuštění preview kamery s AR překrytím"""
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            print("❌ Nelze otevřít kameru")
            return False
        
        # Nastavení rozlišení kamery
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        
        self.camera_running = True
        
        print("📸 AR Tetování spuštěno!")
        print("Ovládání:")
        print("  SPACE - Pořízení snímku")
        print("  Q - Ukončení")
        print("  1-9 - Změna části těla")
        print("  + / - - Změna průhlednosti")
        print("  T - Zapnout/vypnout 3D efekt")
        print("  L - Zobrazit/skrýt landmarks")
        
        body_parts_list = list(self.ar_overlay.body_parts_mapping.keys())
        
        # FPS počítadlo
        fps_counter = 0
        fps_time = cv2.getTickCount()
        
        while self.camera_running:
            ret, frame = cap.read()
            
            if not ret:
                print("❌ Nelze načíst snímek z kamery")
                break
            
            # Horizontální převrácení pro zrcadlový efekt
            frame = cv2.flip(frame, 1)
            
            # FPS výpočet
            fps_counter += 1
            if fps_counter % 30 == 0:
                current_time = cv2.getTickCount()
                fps = 30.0 / ((current_time - fps_time) / cv2.getTickFrequency())
                fps_time = current_time
            
            if self.current_tattoo is not None:
                # Detekce těla
                landmarks = self.ar_overlay.detect_body_landmarks(frame)
                
                if landmarks:
                    # Výpočet pozice tetování
                    position = self.ar_overlay.calculate_tattoo_position(
                        landmarks, self.current_body_part, frame.shape
                    )
                    
                    if position and position['confidence'] > 0.5:
                        # 3D efekt (před aplikací tetování)
                        if self.settings['enable_3d']:
                            frame = self.ar_overlay.create_3d_effect(frame, landmarks, position)
                        
                        # Aplikace tetování
                        frame, success = self.ar_overlay.apply_tattoo_overlay(
                            frame, self.current_tattoo, position, self.settings['opacity']
                        )
                        
                        if success:
                            # Zobrazení informací o pozici
                            part_info = self.ar_overlay.body_parts_mapping[self.current_body_part]
                            cv2.putText(frame, f"Cast tela: {part_info['name']}", 
                                      (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                            cv2.putText(frame, f"Pozice: ({position['x']}, {position['y']})", 
                                      (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                            cv2.putText(frame, f"Jistota: {position['confidence']:.2f}", 
                                      (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        else:
                            cv2.putText(frame, "Chyba pri aplikaci tetovani", 
                                      (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                    else:
                        cv2.putText(frame, f"Cast tela '{self.current_body_part}' nedetekována", 
                                  (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
                    
                    # Zobrazení landmarks pokud je povoleno
                    if self.settings['show_landmarks'] and 'pose' in landmarks:
                        self.ar_overlay.mp_drawing.draw_landmarks(
                            frame, landmarks['pose'], self.ar_overlay.mp_pose.POSE_CONNECTIONS
                        )
                else:
                    cv2.putText(frame, "Telo nedetekovan - postavte se cele do kamery", 
                              (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            else:
                cv2.putText(frame, "Nactete navrh tetovani", 
                          (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            # Zobrazení nastavení
            settings_y = frame.shape[0] - 120
            cv2.putText(frame, f"Pruhlednost: {self.settings['opacity']:.1f}", 
                      (10, settings_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, f"3D efekt: {'ON' if self.settings['enable_3d'] else 'OFF'}", 
                      (10, settings_y + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, f"Landmarks: {'ON' if self.settings['show_landmarks'] else 'OFF'}", 
                      (10, settings_y + 50), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # FPS zobrazení
            if fps_counter > 30:
                cv2.putText(frame, f"FPS: {fps:.1f}", 
                          (frame.shape[1] - 120, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Zobrazení snímku
            cv2.imshow('AR Tetování - Preview', frame)
            
            # Zpracování kláves
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord(' '):
                # Pořízení snímku
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"tattoo_preview_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                print(f"📷 Snímek uložen: {filename}")
            elif key >= ord('1') and key <= ord('9'):
                # Změna části těla
                index = key - ord('1')
                if index < len(body_parts_list):
                    self.set_body_part(body_parts_list[index])
            elif key == ord('+') or key == ord('='):
                # Zvýšení průhlednosti
                self.settings['opacity'] = min(1.0, self.settings['opacity'] + 0.1)
                print(f"⚙️ Průhlednost: {self.settings['opacity']:.1f}")
            elif key == ord('-'):
                # Snížení průhlednosti
                self.settings['opacity'] = max(0.1, self.settings['opacity'] - 0.1)
                print(f"⚙️ Průhlednost: {self.settings['opacity']:.1f}")
            elif key == ord('t'):
                # Přepnutí 3D efektu
                self.settings['enable_3d'] = not self.settings['enable_3d']
                print(f"⚙️ 3D efekt: {'ON' if self.settings['enable_3d'] else 'OFF'}")
            elif key == ord('l'):
                # Přepnutí zobrazení landmarks
                self.settings['show_landmarks'] = not self.settings['show_landmarks']
                print(f"⚙️ Landmarks: {'ON' if self.settings['show_landmarks'] else 'OFF'}")
        
        cap.release()
        cv2.destroyAllWindows()
        self.camera_running = False
        print("📸 AR aplikace ukončena")
        return True
    
    def process_single_image(self, image_path, output_path=None):
        """Zpracování jednoho obrázku s aplikací tetování"""
        try:
            image = cv2.imread(image_path)
            if image is None:
                print(f"❌ Nelze načíst obrázek: {image_path}")
                return False
            
            if self.current_tattoo is None:
                print("❌ Nejprve načtěte návrh tetování")
                return False
            
            print(f"🔍 Analyzuji obrázek: {image_path}")
            
            # Detekce těla
            landmarks = self.ar_overlay.detect_body_landmarks(image)
            
            if not landmarks:
                print("❌ Na obrázku nebylo detekováno tělo")
                return False
            
            # Výpočet pozice tetování
            position = self.ar_overlay.calculate_tattoo_position(
                landmarks, self.current_body_part, image.shape
            )
            
            if not position:
                print(f"❌ Nelze určit pozici pro část těla: {self.current_body_part}")
                return False
            
            print(f"✅ Pozice nalezena: ({position['x']}, {position['y']}) s jistotou {position['confidence']:.2f}")
            
            # 3D efekt
            if self.settings['enable_3d']:
                image = self.ar_overlay.create_3d_effect(image, landmarks, position)
            
            # Aplikace tetování
            result, success = self.ar_overlay.apply_tattoo_overlay(
                image, self.current_tattoo, position, self.settings['opacity']
            )
            
            if not success:
                print("❌ Chyba při aplikaci tetování")
                return False
            
            # Uložení výsledku
            if output_path is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_path = f"tattoo_result_{timestamp}.jpg"
            
            cv2.imwrite(output_path, result)
            print(f"✅ Výsledek uložen: {output_path}")
            return True
            
        except Exception as e:
            print(f"❌ Chyba při zpracování obrázku: {e}")
            return False

    def list_body_parts(self):
        """Výpis dostupných částí těla"""
        print("\\n🎯 DOSTUPNÉ ČÁSTI TĚLA:")
        print("=" * 40)
        
        body_parts = self.ar_overlay.get_available_body_parts()
        for i, (key, name, description) in enumerate(body_parts, 1):
            current = "👈 AKTUÁLNÍ" if key == self.current_body_part else ""
            print(f"{i:2d}. {name:15s} - {description} {current}")
        
        print(f"\\n💡 Pro změnu použijte: app.set_body_part('klíč')")

# Demo a testování
def demo_ar_tattoo():
    """Demo funkce pro testování AR tetování"""
    print("🎮 AR TETOVÁNÍ - DEMO")
    print("=" * 30)
    
    # Inicializace aplikace
    app = TattooARApp()
    
    # Výpis dostupných částí těla
    app.list_body_parts()
    
    print("\\n💡 POUŽITÍ:")
    print("1. app.load_tattoo_design('path/to/tattoo.jpg')  # Načtení tetování")
    print("2. app.set_body_part('left_shoulder')            # Výběr části těla")
    print("3. app.start_camera_preview()                    # Spuštění AR preview")
    print("4. app.process_single_image('photo.jpg')         # Zpracování fotky")
    
    print("\\n⚙️ NASTAVENÍ:")
    print("- app.update_settings(opacity=0.9)              # Průhlednost")
    print("- app.update_settings(enable_3d=False)          # 3D efekt")
    print("- app.update_settings(show_landmarks=True)      # Landmarks")
    
    return app

# Export hlavních tříd
__all__ = ['ARTattooOverlay', 'TattooARApp', 'demo_ar_tattoo']

if __name__ == "__main__":
    demo_ar_tattoo()