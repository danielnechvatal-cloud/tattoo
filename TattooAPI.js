// src/services/TattooAPI.js - Služba pro komunikaci s backend API
import AsyncStorage from '@react-native-async-storage/async-storage';

const API_BASE_URL = __DEV__ 
  ? 'http://localhost:5000/api'  // Development
  : 'https://your-production-api.com/api';  // Production

class TattooAPIService {
  constructor() {
    this.baseURL = API_BASE_URL;
    this.timeout = 30000; // 30 sekund
  }

  // Pomocná metoda pro HTTP požadavky
  async makeRequest(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    const defaultOptions = {
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
      timeout: this.timeout,
    };

    // Přidání auth tokenu pokud existuje
    try {
      const token = await AsyncStorage.getItem('authToken');
      if (token) {
        defaultOptions.headers['Authorization'] = `Bearer ${token}`;
      }
    } catch (error) {
      console.warn('Nelze načíst auth token:', error);
    }

    const requestOptions = {
      ...defaultOptions,
      ...options,
      headers: {
        ...defaultOptions.headers,
        ...options.headers,
      },
    };

    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), this.timeout);

      const response = await fetch(url, {
        ...requestOptions,
        signal: controller.signal,
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const data = await response.json();
      return data;

    } catch (error) {
      if (error.name === 'AbortError') {
        throw new Error('Požadavek vypršel (timeout)');
      }
      
      if (error.message.includes('Network request failed')) {
        throw new Error('Chyba připojení k serveru');
      }

      throw error;
    }
  }

  // GET požadavek
  async get(endpoint, params = {}) {
    const queryString = new URLSearchParams(params).toString();
    const url = queryString ? `${endpoint}?${queryString}` : endpoint;
    
    return this.makeRequest(url, {
      method: 'GET',
    });
  }

  // POST požadavek
  async post(endpoint, data = {}) {
    return this.makeRequest(endpoint, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  // PUT požadavek
  async put(endpoint, data = {}) {
    return this.makeRequest(endpoint, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  // DELETE požadavek
  async delete(endpoint) {
    return this.makeRequest(endpoint, {
      method: 'DELETE',
    });
  }

  // API metody pro tetování

  /**
   * Kontrola stavu API
   */
  async healthCheck() {
    return this.get('/health');
  }

  /**
   * Registrace nového uživatele
   */
  async registerUser(username, email) {
    return this.post('/register', {
      username,
      email,
    });
  }

  /**
   * Přihlášení uživatele
   */
  async loginUser(username) {
    return this.post('/login', {
      username,
    });
  }

  /**
   * Generování návrhu tetování
   */
  async generateTattoo(prompt, style, userId, aiModel = 'demo') {
    return this.post('/generate-tattoo', {
      prompt,
      style,
      user_id: userId,
      ai_model: aiModel,
    });
  }

  /**
   * Získání návrhů uživatele
   */
  async getUserDesigns(userId, page = 1, perPage = 10, favoritesOnly = false) {
    return this.get(`/user-designs/${userId}`, {
      page,
      per_page: perPage,
      favorites: favoritesOnly.toString(),
    });
  }

  /**
   * Získání konkrétního návrhu
   */
  async getDesign(designId) {
    return this.get(`/design/${designId}`);
  }

  /**
   * Přidání/odebrání z oblíbených
   */
  async toggleFavorite(designId) {
    return this.post('/favorite-design', {
      design_id: designId,
    });
  }

  /**
   * Smazání návrhu
   */
  async deleteDesign(designId) {
    return this.delete(`/delete-design/${designId}`);
  }

  /**
   * Získání stylů tetování
   */
  async getTattooStyles() {
    return this.get('/styles');
  }

  /**
   * Vyhledávání v návrzích
   */
  async searchDesigns(query, userId, style, page = 1, perPage = 10) {
    return this.get('/search-designs', {
      q: query,
      user_id: userId,
      style,
      page,
      per_page: perPage,
    });
  }

  /**
   * Statistiky uživatele
   */
  async getUserStats(userId) {
    return this.get(`/stats/${userId}`);
  }

  // Offline podpora - cache management
  
  /**
   * Uložení dat do cache
   */
  async cacheData(key, data, expirationMinutes = 60) {
    try {
      const cacheItem = {
        data,
        timestamp: Date.now(),
        expiration: expirationMinutes * 60 * 1000,
      };
      await AsyncStorage.setItem(`cache_${key}`, JSON.stringify(cacheItem));
    } catch (error) {
      console.warn('Nelze uložit do cache:', error);
    }
  }

  /**
   * Získání dat z cache
   */
  async getCachedData(key) {
    try {
      const cachedItem = await AsyncStorage.getItem(`cache_${key}`);
      if (!cachedItem) return null;

      const { data, timestamp, expiration } = JSON.parse(cachedItem);
      const now = Date.now();

      if (now - timestamp > expiration) {
        // Cache vypršela
        await AsyncStorage.removeItem(`cache_${key}`);
        return null;
      }

      return data;
    } catch (error) {
      console.warn('Nelze načíst z cache:', error);
      return null;
    }
  }

  /**
   * Vymazání cache
   */
  async clearCache() {
    try {
      const keys = await AsyncStorage.getAllKeys();
      const cacheKeys = keys.filter(key => key.startsWith('cache_'));
      await AsyncStorage.multiRemove(cacheKeys);
      console.log('Cache vymazána');
    } catch (error) {
      console.warn('Nelze vymazat cache:', error);
    }
  }

  // Offline režim - metody s fallback
  
  /**
   * Získání stylů s offline podporou
   */
  async getTattooStylesWithCache() {
    const cacheKey = 'tattoo_styles';
    
    try {
      // Zkusit načíst z API
      const response = await this.getTattooStyles();
      
      // Uložit do cache
      await this.cacheData(cacheKey, response, 1440); // 24 hodin
      
      return response;
    } catch (error) {
      console.warn('API nedostupné, používám cache:', error.message);
      
      // Fallback na cache
      const cachedData = await this.getCachedData(cacheKey);
      if (cachedData) {
        return cachedData;
      }
      
      // Poslední fallback - hardcoded data
      return {
        success: true,
        styles: [
          { id: 'traditional', name: 'Tradiční', description: 'Klasický americký styl' },
          { id: 'realistic', name: 'Realistický', description: 'Fotorealistické návrhy' },
          { id: 'minimalist', name: 'Minimalistický', description: 'Jednoduché linie' },
          { id: 'tribal', name: 'Tribal', description: 'Kmenové vzory' },
          { id: 'japanese', name: 'Japonský', description: 'Tradiční japonský styl' },
          { id: 'geometric', name: 'Geometrický', description: 'Matematické vzory' },
          { id: 'watercolor', name: 'Akvarelový', description: 'Barevné efekty' },
          { id: 'blackwork', name: 'Blackwork', description: 'Černá grafika' },
        ],
      };
    }
  }

  /**
   * Získání návrhů s offline podporou
   */
  async getUserDesignsWithCache(userId, page = 1, perPage = 10, favoritesOnly = false) {
    const cacheKey = `user_designs_${userId}_${page}_${perPage}_${favoritesOnly}`;
    
    try {
      const response = await this.getUserDesigns(userId, page, perPage, favoritesOnly);
      await this.cacheData(cacheKey, response, 30); // 30 minut
      return response;
    } catch (error) {
      console.warn('API nedostupné, používám cache:', error.message);
      const cachedData = await this.getCachedData(cacheKey);
      
      if (cachedData) {
        return cachedData;
      }
      
      // Prázdná data jako fallback
      return {
        success: true,
        designs: [],
        pagination: {
          page: 1,
          pages: 0,
          total: 0,
        },
      };
    }
  }

  // Batch operace pro optimalizaci

  /**
   * Batch upload návrhů (pro synchronizaci offline změn)
   */
  async syncOfflineChanges() {
    try {
      const offlineChanges = await AsyncStorage.getItem('offline_changes');
      if (!offlineChanges) return true;

      const changes = JSON.parse(offlineChanges);
      
      for (const change of changes) {
        try {
          switch (change.type) {
            case 'favorite':
              await this.toggleFavorite(change.designId);
              break;
            case 'delete':
              await this.deleteDesign(change.designId);
              break;
            // Další typy změn...
          }
        } catch (error) {
          console.warn(`Nelze synchronizovat změnu ${change.type}:`, error);
        }
      }

      // Vymazat offline změny po úspěšné synchronizaci
      await AsyncStorage.removeItem('offline_changes');
      console.log('Offline změny synchronizovány');
      
      return true;
    } catch (error) {
      console.error('Chyba při synchronizaci:', error);
      return false;
    }
  }

  /**
   * Přidání offline změny do queue
   */
  async addOfflineChange(type, data) {
    try {
      const existingChanges = await AsyncStorage.getItem('offline_changes');
      const changes = existingChanges ? JSON.parse(existingChanges) : [];
      
      changes.push({
        type,
        ...data,
        timestamp: Date.now(),
      });

      await AsyncStorage.setItem('offline_changes', JSON.stringify(changes));
    } catch (error) {
      console.warn('Nelze uložit offline změnu:', error);
    }
  }

  // Utility metody

  /**
   * Kontrola dostupnosti internetu
   */
  async isOnline() {
    try {
      const response = await this.healthCheck();
      return response.status === 'OK';
    } catch (error) {
      return false;
    }
  }

  /**
   * Získání velikosti cache
   */
  async getCacheSize() {
    try {
      const keys = await AsyncStorage.getAllKeys();
      const cacheKeys = keys.filter(key => key.startsWith('cache_'));
      
      let totalSize = 0;
      for (const key of cacheKeys) {
        const item = await AsyncStorage.getItem(key);
        if (item) {
          totalSize += new Blob([item]).size;
        }
      }
      
      return {
        itemCount: cacheKeys.length,
        sizeBytes: totalSize,
        sizeMB: (totalSize / 1024 / 1024).toFixed(2),
      };
    } catch (error) {
      console.warn('Nelze vypočítat velikost cache:', error);
      return { itemCount: 0, sizeBytes: 0, sizeMB: '0' };
    }
  }
}

// Singleton instance
export const TattooAPI = new TattooAPIService();

// Default export pro zpětnou kompatibilitu
export default TattooAPI;