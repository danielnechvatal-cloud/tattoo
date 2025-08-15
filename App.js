// App.js - Hlavní React Native aplikace pro návrhy tetování
import React, { useState, useEffect } from 'react';
import {
  StyleSheet,
  Text,
  View,
  StatusBar,
  Alert,
  Platform,
} from 'react-native';
import { NavigationContainer } from '@react-navigation/native';
import { createStackNavigator } from '@react-navigation/stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import Icon from 'react-native-vector-icons/MaterialIcons';
import AsyncStorage from '@react-native-async-storage/async-storage';
import SplashScreen from 'react-native-splash-screen';

// Import komponent
import GenerateScreen from './src/screens/GenerateScreen';
import GalleryScreen from './src/screens/GalleryScreen';
import DesignResultScreen from './src/screens/DesignResultScreen';
import ARPreviewScreen from './src/screens/ARPreviewScreen';
import ProfileScreen from './src/screens/ProfileScreen';
import OnboardingScreen from './src/screens/OnboardingScreen';
import LoginScreen from './src/screens/LoginScreen';

// Import služeb
import { TattooAPI } from './src/services/TattooAPI';
import { UserContext } from './src/context/UserContext';
import { ThemeContext } from './src/context/ThemeContext';

// Import témat
import { lightTheme, darkTheme } from './src/themes';

const Stack = createStackNavigator();
const Tab = createBottomTabNavigator();

// Hlavní Tab Navigator
const TabNavigator = () => (
  <Tab.Navigator
    screenOptions={({ route }) => ({
      tabBarIcon: ({ focused, color, size }) => {
        let iconName;
        
        switch (route.name) {
          case 'Generate':
            iconName = focused ? 'brush' : 'brush';
            break;
          case 'Gallery':
            iconName = focused ? 'photo-library' : 'photo-library';
            break;
          case 'AR':
            iconName = focused ? 'camera-alt' : 'camera-alt';
            break;
          case 'Profile':
            iconName = focused ? 'person' : 'person-outline';
            break;
          default:
            iconName = 'help';
        }
        
        return <Icon name={iconName} size={size} color={color} />;
      },
      tabBarActiveTintColor: '#E91E63',
      tabBarInactiveTintColor: '#757575',
      tabBarStyle: {
        backgroundColor: '#FFFFFF',
        borderTopWidth: 1,
        borderTopColor: '#E0E0E0',
        height: Platform.OS === 'ios' ? 85 : 65,
        paddingBottom: Platform.OS === 'ios' ? 25 : 10,
        paddingTop: 8,
      },
      tabBarLabelStyle: {
        fontSize: 12,
        fontWeight: '600',
      },
      headerShown: false,
    })}
  >
    <Tab.Screen 
      name="Generate" 
      component={GenerateScreen} 
      options={{ title: 'Vytvořit' }}
    />
    <Tab.Screen 
      name="Gallery" 
      component={GalleryScreen} 
      options={{ title: 'Galerie' }}
    />
    <Tab.Screen 
      name="AR" 
      component={ARPreviewScreen} 
      options={{ title: 'AR Preview' }}
    />
    <Tab.Screen 
      name="Profile" 
      component={ProfileScreen} 
      options={{ title: 'Profil' }}
    />
  </Tab.Navigator>
);

// Hlavní App komponenta
const App = () => {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [showOnboarding, setShowOnboarding] = useState(false);
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [apiConnected, setApiConnected] = useState(false);

  // Inicializace aplikace
  useEffect(() => {
    initializeApp();
  }, []);

  const initializeApp = async () => {
    try {
      // Skrytí splash screen po inicializaci
      if (SplashScreen) {
        SplashScreen.hide();
      }

      // Kontrola prvního spuštění
      const hasLaunched = await AsyncStorage.getItem('hasLaunched');
      if (!hasLaunched) {
        setShowOnboarding(true);
        await AsyncStorage.setItem('hasLaunched', 'true');
      }

      // Načtení uživatelských preferencí
      const savedUser = await AsyncStorage.getItem('user');
      const savedTheme = await AsyncStorage.getItem('theme');
      
      if (savedUser) {
        setUser(JSON.parse(savedUser));
      }
      
      if (savedTheme === 'dark') {
        setIsDarkMode(true);
      }

      // Test připojení k API
      await testAPIConnection();
      
    } catch (error) {
      console.error('Chyba při inicializaci:', error);
      Alert.alert('Chyba', 'Problém při spuštění aplikace');
    } finally {
      setIsLoading(false);
    }
  };

  const testAPIConnection = async () => {
    try {
      const response = await TattooAPI.healthCheck();
      if (response.status === 'OK') {
        setApiConnected(true);
        console.log('✅ API připojení úspěšné');
      }
    } catch (error) {
      console.warn('⚠️ API nedostupné:', error.message);
      setApiConnected(false);
    }
  };

  const handleLogin = async (userData) => {
    try {
      setUser(userData);
      await AsyncStorage.setItem('user', JSON.stringify(userData));
      console.log('✅ Uživatel přihlášen:', userData.username);
    } catch (error) {
      console.error('Chyba při přihlášení:', error);
      Alert.alert('Chyba', 'Nepodařilo se uložit přihlášení');
    }
  };

  const handleLogout = async () => {
    try {
      setUser(null);
      await AsyncStorage.removeItem('user');
      console.log('✅ Uživatel odhlášen');
    } catch (error) {
      console.error('Chyba při odhlášení:', error);
    }
  };

  const toggleTheme = async () => {
    try {
      const newTheme = !isDarkMode;
      setIsDarkMode(newTheme);
      await AsyncStorage.setItem('theme', newTheme ? 'dark' : 'light');
      console.log('🎨 Téma změněno na:', newTheme ? 'dark' : 'light');
    } catch (error) {
      console.error('Chyba při změně tématu:', error);
    }
  };

  const completeOnboarding = () => {
    setShowOnboarding(false);
  };

  // Loading screen
  if (isLoading) {
    return (
      <View style={styles.loadingContainer}>
        <Icon name="brush" size={64} color="#E91E63" />
        <Text style={styles.loadingText}>Načítání...</Text>
        <Text style={styles.loadingSubtext}>Připravujeme aplikaci pro vás</Text>
      </View>
    );
  }

  // Onboarding screen
  if (showOnboarding) {
    return (
      <OnboardingScreen onComplete={completeOnboarding} />
    );
  }

  const theme = isDarkMode ? darkTheme : lightTheme;

  return (
    <ThemeContext.Provider value={{ theme, isDarkMode, toggleTheme }}>
      <UserContext.Provider 
        value={{ 
          user, 
          setUser: handleLogin, 
          logout: handleLogout,
          apiConnected 
        }}
      >
        <NavigationContainer theme={theme}>
          <StatusBar
            barStyle={isDarkMode ? 'light-content' : 'dark-content'}
            backgroundColor={theme.colors.primary}
          />
          
          <Stack.Navigator
            screenOptions={{
              headerStyle: {
                backgroundColor: theme.colors.background,
                elevation: 0,
                shadowOpacity: 0,
                borderBottomWidth: 1,
                borderBottomColor: theme.colors.border,
              },
              headerTintColor: theme.colors.text,
              headerTitleStyle: {
                fontWeight: '600',
                fontSize: 18,
              },
            }}
          >
            {!user ? (
              // Nepřihlášený uživatel - zobrazit login
              <Stack.Screen 
                name="Login" 
                component={LoginScreen}
                options={{ headerShown: false }}
              />
            ) : (
              // Přihlášený uživatel - hlavní aplikace
              <>
                <Stack.Screen 
                  name="Main" 
                  component={TabNavigator}
                  options={{ headerShown: false }}
                />
                <Stack.Screen 
                  name="DesignResult" 
                  component={DesignResultScreen}
                  options={{ 
                    title: 'Výsledek návrhu',
                    headerBackTitle: 'Zpět'
                  }}
                />
                <Stack.Screen 
                  name="ARPreview" 
                  component={ARPreviewScreen}
                  options={{ 
                    title: 'AR Náhled',
                    headerBackTitle: 'Zpět'
                  }}
                />
              </>
            )}
          </Stack.Navigator>
          
          {/* Offline indikátor */}
          {!apiConnected && (
            <View style={styles.offlineContainer}>
              <Icon name="cloud-off" size={16} color="#FFF" />
              <Text style={styles.offlineText}>Offline režim</Text>
            </View>
          )}
        </NavigationContainer>
      </UserContext.Provider>
    </ThemeContext.Provider>
  );
};

const styles = StyleSheet.create({
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#F5F5F5',
  },
  loadingText: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#333',
    marginTop: 16,
  },
  loadingSubtext: {
    fontSize: 16,
    color: '#666',
    marginTop: 8,
  },
  offlineContainer: {
    position: 'absolute',
    top: Platform.OS === 'ios' ? 45 : 25,
    left: 0,
    right: 0,
    backgroundColor: '#FF5722',
    paddingVertical: 4,
    paddingHorizontal: 16,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1000,
  },
  offlineText: {
    color: '#FFF',
    fontSize: 12,
    fontWeight: '600',
    marginLeft: 4,
  },
});

export default App;