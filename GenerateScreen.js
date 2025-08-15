// src/screens/GenerateScreen.js - Obrazovka pro generování tetování
import React, { useState, useEffect, useContext } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  ScrollView,
  ActivityIndicator,
  Alert,
  StyleSheet,
  Dimensions,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import Icon from 'react-native-vector-icons/MaterialIcons';
import LinearGradient from 'react-native-linear-gradient';

import { TattooAPI } from '../services/TattooAPI';
import { UserContext } from '../context/UserContext';
import { ThemeContext } from '../context/ThemeContext';
import StyleSelector from '../components/StyleSelector';
import PromptSuggestions from '../components/PromptSuggestions';
import LoadingAnimation from '../components/LoadingAnimation';

const { width } = Dimensions.get('window');

const GenerateScreen = ({ navigation }) => {
  const { user, apiConnected } = useContext(UserContext);
  const { theme } = useContext(ThemeContext);
  
  const [prompt, setPrompt] = useState('');
  const [selectedStyle, setSelectedStyle] = useState('traditional');
  const [loading, setLoading] = useState(false);
  const [styles, setStyles] = useState([]);
  const [suggestions, setSuggestions] = useState([]);

  useEffect(() => {
    loadStyles();
    loadSuggestions();
  }, []);

  const loadStyles = async () => {
    try {
      const response = await TattooAPI.getTattooStyles();
      if (response.success) {
        setStyles(response.styles);
      }
    } catch (error) {
      console.error('Chyba při načítání stylů:', error);
      // Fallback styly pro offline režim
      setStyles([
        { id: 'traditional', name: 'Tradiční', description: 'Klasický americký styl' },
        { id: 'realistic', name: 'Realistický', description: 'Fotorealistické návrhy' },
        { id: 'minimalist', name: 'Minimalistický', description: 'Jednoduché linie' },
        { id: 'tribal', name: 'Tribal', description: 'Kmenové vzory' }
      ]);
    }
  };

  const loadSuggestions = () => {
    const promptSuggestions = [
      { text: 'drak s růžemi', style: 'japanese' },
      { text: 'geometrická mandala', style: 'geometric' },
      { text: 'vlk v lese', style: 'realistic' },
      { text: 'jednoduchý symbol nekonečna', style: 'minimalist' },
      { text: 'růže s trny', style: 'traditional' },
      { text: 'tribal šipka', style: 'tribal' },
      { text: 'barevný motýl', style: 'watercolor' },
      { text: 'černá silueta orla', style: 'blackwork' }
    ];
    setSuggestions(promptSuggestions);
  };

  const handleGenerate = async () => {
    if (!prompt.trim()) {
      Alert.alert('Chyba', 'Zadejte prosím popis vašeho tetování');
      return;
    }

    if (!apiConnected) {
      Alert.alert(
        'Offline režim', 
        'Pro generování návrhů je potřeba připojení k internetu',
        [{ text: 'OK' }]
      );
      return;
    }

    setLoading(true);
    
    try {
      const result = await TattooAPI.generateTattoo(
        prompt, 
        selectedStyle, 
        user?.id || 1,
        'demo' // nebo 'openai' pro skutečné AI
      );
      
      if (result.success) {
        navigation.navigate('DesignResult', { 
          design: result.design,
          prompt: prompt,
          style: selectedStyle
        });
      } else {
        Alert.alert('Chyba', result.error || 'Nepodařilo se vygenerovat návrh');
      }
    } catch (error) {
      console.error('Chyba při generování:', error);
      Alert.alert('Chyba', 'Něco se pokazilo. Zkuste to prosím znovu.');
    } finally {
      setLoading(false);
    }
  };

  const handleSuggestionPress = (suggestion) => {
    setPrompt(suggestion.text);
    setSelectedStyle(suggestion.style);
  };

  const clearPrompt = () => {
    setPrompt('');
  };

  const getSelectedStyleInfo = () => {
    return styles.find(s => s.id === selectedStyle) || styles[0];
  };

  if (loading) {
    return (
      <View style={[styles.container, styles.loadingContainer]}>
        <LoadingAnimation />
        <Text style={[styles.loadingText, { color: theme.colors.text }]}>
          Vytvářím váš návrh tetování...
        </Text>
        <Text style={[styles.loadingSubtext, { color: theme.colors.textSecondary }]}>
          Může to trvat až 30 sekund
        </Text>
      </View>
    );
  }

  return (
    <KeyboardAvoidingView 
      style={[styles.container, { backgroundColor: theme.colors.background }]}
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
    >
      {/* Header */}
      <LinearGradient
        colors={['#E91E63', '#AD1457']}
        style={styles.header}
      >
        <Text style={styles.headerTitle}>Vytvořte svůj návrh</Text>
        <Text style={styles.headerSubtitle}>
          Popište vaše představy a nechte AI vytvořit jedinečný návrh tetování
        </Text>
      </LinearGradient>

      <ScrollView 
        style={styles.scrollView}
        showsVerticalScrollIndicator={false}
        keyboardShouldPersistTaps="handled"
      >
        {/* Prompt Input */}
        <View style={styles.section}>
          <Text style={[styles.sectionTitle, { color: theme.colors.text }]}>
            Popis tetování
          </Text>
          <View style={[styles.inputContainer, { borderColor: theme.colors.border }]}>
            <TextInput
              style={[styles.textInput, { color: theme.colors.text }]}
              placeholder="Např: drak s růžemi, geometrické tvary, citát o síle..."
              placeholderTextColor={theme.colors.textSecondary}
              value={prompt}
              onChangeText={setPrompt}
              multiline
              numberOfLines={4}
              textAlignVertical="top"
            />
            {prompt.length > 0 && (
              <TouchableOpacity 
                style={styles.clearButton}
                onPress={clearPrompt}
              >
                <Icon name="clear" size={20} color={theme.colors.textSecondary} />
              </TouchableOpacity>
            )}
          </View>
          
          {/* Počítadlo znaků */}
          <Text style={[styles.characterCount, { color: theme.colors.textSecondary }]}>
            {prompt.length}/500 znaků
          </Text>
        </View>

        {/* Návrhy promptů */}
        <PromptSuggestions 
          suggestions={suggestions}
          onSuggestionPress={handleSuggestionPress}
          theme={theme}
        />

        {/* Style Selector */}
        <View style={styles.section}>
          <Text style={[styles.sectionTitle, { color: theme.colors.text }]}>
            Styl tetování
          </Text>
          <StyleSelector
            styles={styles}
            selectedStyle={selectedStyle}
            onStyleSelect={setSelectedStyle}
            theme={theme}
          />
          
          {/* Info o vybraném stylu */}
          {getSelectedStyleInfo() && (
            <View style={[styles.styleInfo, { backgroundColor: theme.colors.surface }]}>
              <Icon name="info" size={20} color={theme.colors.primary} />
              <Text style={[styles.styleInfoText, { color: theme.colors.text }]}>
                {getSelectedStyleInfo().description}
              </Text>
            </View>
          )}
        </View>

        {/* AI Model Selector */}
        <View style={styles.section}>
          <Text style={[styles.sectionTitle, { color: theme.colors.text }]}>
            AI Model
          </Text>
          <View style={styles.modelSelector}>
            <TouchableOpacity style={[styles.modelOption, styles.modelSelected]}>
              <Icon name="auto-awesome" size={20} color="#FFF" />
              <Text style={styles.modelOptionText}>Demo AI</Text>
            </TouchableOpacity>
            <TouchableOpacity style={[styles.modelOption, styles.modelDisabled]}>
              <Icon name="lock" size={20} color="#999" />
              <Text style={[styles.modelOptionText, { color: '#999' }]}>OpenAI (Pro)</Text>
            </TouchableOpacity>
          </View>
        </View>
      </ScrollView>

      {/* Generate Button */}
      <View style={[styles.bottomContainer, { backgroundColor: theme.colors.background }]}>
        <TouchableOpacity
          style={[
            styles.generateButton,
            !prompt.trim() && styles.generateButtonDisabled
          ]}
          onPress={handleGenerate}
          disabled={!prompt.trim() || loading}
        >
          <LinearGradient
            colors={prompt.trim() ? ['#E91E63', '#AD1457'] : ['#CCCCCC', '#999999']}
            style={styles.generateButtonGradient}
          >
            <Icon name="auto-awesome" size={24} color="white" />
            <Text style={styles.generateButtonText}>
              Vytvořit návrh
            </Text>
          </LinearGradient>
        </TouchableOpacity>
        
        {/* Status indikátor */}
        <View style={styles.statusContainer}>
          <Icon 
            name={apiConnected ? "cloud-done" : "cloud-off"} 
            size={16} 
            color={apiConnected ? "#4CAF50" : "#FF5722"} 
          />
          <Text style={[
            styles.statusText, 
            { color: apiConnected ? "#4CAF50" : "#FF5722" }
          ]}>
            {apiConnected ? "Online" : "Offline"}
          </Text>
        </View>
      </View>
    </KeyboardAvoidingView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  loadingContainer: {
    justifyContent: 'center',
    alignItems: 'center',
  },
  header: {
    paddingTop: Platform.OS === 'ios' ? 60 : 40,
    paddingBottom: 30,
    paddingHorizontal: 20,
  },
  headerTitle: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 8,
  },
  headerSubtitle: {
    fontSize: 16,
    color: '#FFFFFF',
    opacity: 0.9,
    lineHeight: 22,
  },
  scrollView: {
    flex: 1,
  },
  section: {
    padding: 20,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    marginBottom: 12,
  },
  inputContainer: {
    borderWidth: 1,
    borderRadius: 12,
    backgroundColor: '#FFFFFF',
    minHeight: 120,
    position: 'relative',
  },
  textInput: {
    padding: 16,
    fontSize: 16,
    textAlignVertical: 'top',
    minHeight: 120,
  },
  clearButton: {
    position: 'absolute',
    top: 10,
    right: 10,
    padding: 4,
  },
  characterCount: {
    fontSize: 12,
    textAlign: 'right',
    marginTop: 4,
  },
  styleInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 12,
    borderRadius: 8,
    marginTop: 8,
  },
  styleInfoText: {
    flex: 1,
    marginLeft: 8,
    fontSize: 14,
  },
  modelSelector: {
    flexDirection: 'row',
    gap: 12,
  },
  modelOption: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 12,
    borderRadius: 8,
    gap: 8,
  },
  modelSelected: {
    backgroundColor: '#E91E63',
  },
  modelDisabled: {
    backgroundColor: '#F5F5F5',
  },
  modelOptionText: {
    color: '#FFFFFF',
    fontWeight: '600',
  },
  bottomContainer: {
    padding: 20,
    borderTopWidth: 1,
    borderTopColor: '#E0E0E0',
  },
  generateButton: {
    borderRadius: 12,
    overflow: 'hidden',
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.25,
    shadowRadius: 3.84,
  },
  generateButtonDisabled: {
    elevation: 0,
    shadowOpacity: 0,
  },
  generateButtonGradient: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 16,
    gap: 8,
  },
  generateButtonText: {
    color: '#FFFFFF',
    fontSize: 18,
    fontWeight: '600',
  },
  statusContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 8,
    gap: 4,
  },
  statusText: {
    fontSize: 12,
    fontWeight: '500',
  },
  loadingText: {
    fontSize: 20,
    fontWeight: '600',
    marginTop: 20,
  },
  loadingSubtext: {
    fontSize: 14,
    marginTop: 8,
    textAlign: 'center',
  },
});

export default GenerateScreen;