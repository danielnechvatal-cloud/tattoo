// src/components/StyleSelector.js - Komponenta pro výběr stylu tetování
import React, { useState } from 'react';
import {
  View,
  Text,
  TouchableOpacity,
  ScrollView,
  StyleSheet,
  Dimensions,
  Modal,
  FlatList,
} from 'react-native';
import Icon from 'react-native-vector-icons/MaterialIcons';
import LinearGradient from 'react-native-linear-gradient';

const { width } = Dimensions.get('window');

const StyleSelector = ({ styles, selectedStyle, onStyleSelect, theme }) => {
  const [showModal, setShowModal] = useState(false);

  const getSelectedStyleInfo = () => {
    return styles.find(style => style.id === selectedStyle) || styles[0];
  };

  const handleStyleSelect = (styleId) => {
    onStyleSelect(styleId);
    setShowModal(false);
  };

  const StyleCard = ({ style, isSelected, onPress }) => (
    <TouchableOpacity
      style={[
        styles.styleCard,
        { backgroundColor: theme.colors.surface },
        isSelected && { borderColor: theme.colors.primary, borderWidth: 2 }
      ]}
      onPress={() => onPress(style.id)}
      activeOpacity={0.7}
    >
      {/* Style Icon */}
      <View style={[
        styles.styleIcon,
        { backgroundColor: isSelected ? theme.colors.primary : theme.colors.background }
      ]}>
        <Icon 
          name={getStyleIcon(style.id)} 
          size={24} 
          color={isSelected ? '#FFFFFF' : theme.colors.text} 
        />
      </View>

      {/* Style Info */}
      <View style={styles.styleInfo}>
        <Text style={[styles.styleName, { color: theme.colors.text }]}>
          {style.name}
        </Text>
        <Text style={[styles.styleDescription, { color: theme.colors.textSecondary }]}>
          {style.description}
        </Text>

        {/* Example keywords */}
        {style.example_keywords && (
          <View style={styles.keywordsContainer}>
            {style.example_keywords.slice(0, 3).map((keyword, index) => (
              <View 
                key={index}
                style={[styles.keywordTag, { backgroundColor: theme.colors.background }]}
              >
                <Text style={[styles.keywordText, { color: theme.colors.textSecondary }]}>
                  {keyword}
                </Text>
              </View>
            ))}
          </View>
        )}
      </View>

      {/* Selection indicator */}
      {isSelected && (
        <View style={styles.selectedIndicator}>
          <Icon name="check-circle" size={20} color={theme.colors.primary} />
        </View>
      )}
    </TouchableOpacity>
  );

  const StyleModal = () => (
    <Modal 
      visible={showModal} 
      animationType="slide" 
      presentationStyle="pageSheet"
      onRequestClose={() => setShowModal(false)}
    >
      <View style={[styles.modalContainer, { backgroundColor: theme.colors.background }]}>
        {/* Modal Header */}
        <View style={[styles.modalHeader, { borderBottomColor: theme.colors.border }]}>
          <Text style={[styles.modalTitle, { color: theme.colors.text }]}>
            Vyberte styl tetování
          </Text>
          <TouchableOpacity
            style={styles.closeButton}
            onPress={() => setShowModal(false)}
          >
            <Icon name="close" size={24} color={theme.colors.text} />
          </TouchableOpacity>
        </View>

        {/* Styles List */}
        <FlatList
          data={styles}
          keyExtractor={(item) => item.id}
          renderItem={({ item }) => (
            <StyleCard
              style={item}
              isSelected={selectedStyle === item.id}
              onPress={handleStyleSelect}
            />
          )}
          contentContainerStyle={styles.modalContent}
          showsVerticalScrollIndicator={false}
        />
      </View>
    </Modal>
  );

  const selectedStyleInfo = getSelectedStyleInfo();

  return (
    <View style={styles.container}>
      {/* Current Selection Display */}
      <TouchableOpacity
        style={[
          styles.currentSelection,
          { 
            backgroundColor: theme.colors.surface,
            borderColor: theme.colors.border 
          }
        ]}
        onPress={() => setShowModal(true)}
        activeOpacity={0.8}
      >
        <View style={styles.currentSelectionContent}>
          <View style={[styles.currentStyleIcon, { backgroundColor: theme.colors.primary }]}>
            <Icon 
              name={getStyleIcon(selectedStyle)} 
              size={20} 
              color="#FFFFFF" 
            />
          </View>
          
          <View style={styles.currentStyleInfo}>
            <Text style={[styles.currentStyleName, { color: theme.colors.text }]}>
              {selectedStyleInfo?.name || 'Vyberte styl'}
            </Text>
            <Text style={[styles.currentStyleDescription, { color: theme.colors.textSecondary }]}>
              {selectedStyleInfo?.description || 'Klepněte pro výběr stylu'}
            </Text>
          </View>
        </View>
        
        <Icon name="keyboard-arrow-down" size={24} color={theme.colors.textSecondary} />
      </TouchableOpacity>

      {/* Quick Style Selector */}
      <ScrollView 
        horizontal 
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.quickSelector}
      >
        {styles.slice(0, 6).map((style) => (
          <TouchableOpacity
            key={style.id}
            style={[
              styles.quickStyleButton,
              {
                backgroundColor: selectedStyle === style.id 
                  ? theme.colors.primary 
                  : theme.colors.surface,
                borderColor: theme.colors.border,
              }
            ]}
            onPress={() => onStyleSelect(style.id)}
            activeOpacity={0.7}
          >
            <Icon 
              name={getStyleIcon(style.id)} 
              size={18} 
              color={selectedStyle === style.id ? '#FFFFFF' : theme.colors.text} 
            />
            <Text 
              style={[
                styles.quickStyleText,
                { 
                  color: selectedStyle === style.id 
                    ? '#FFFFFF' 
                    : theme.colors.text 
                }
              ]}
            >
              {style.name}
            </Text>
          </TouchableOpacity>
        ))}
        
        {/* "More" button */}
        <TouchableOpacity
          style={[
            styles.moreButton,
            { 
              backgroundColor: theme.colors.surface,
              borderColor: theme.colors.border 
            }
          ]}
          onPress={() => setShowModal(true)}
        >
          <Icon name="more-horiz" size={18} color={theme.colors.text} />
          <Text style={[styles.moreButtonText, { color: theme.colors.text }]}>
            Více
          </Text>
        </TouchableOpacity>
      </ScrollView>

      <StyleModal />
    </View>
  );
};

// Pomocná funkce pro získání ikony stylu
const getStyleIcon = (styleId) => {
  const iconMap = {
    traditional: 'star',
    realistic: 'photo-camera',
    minimalist: 'minimize',
    tribal: 'category',
    japanese: 'waves',
    geometric: 'crop_square',
    watercolor: 'palette',
    blackwork: 'invert_colors',
  };
  
  return iconMap[styleId] || 'brush';
};

const styles = StyleSheet.create({
  container: {
    gap: 12,
  },
  currentSelection: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 16,
    borderRadius: 12,
    borderWidth: 1,
  },
  currentSelectionContent: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
  },
  currentStyleIcon: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  currentStyleInfo: {
    flex: 1,
  },
  currentStyleName: {
    fontSize: 16,
    fontWeight: '600',
    marginBottom: 2,
  },
  currentStyleDescription: {
    fontSize: 14,
  },
  quickSelector: {
    paddingHorizontal: 4,
    gap: 8,
  },
  quickStyleButton: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 20,
    borderWidth: 1,
    gap: 6,
  },
  quickStyleText: {
    fontSize: 12,
    fontWeight: '500',
  },
  moreButton: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 20,
    borderWidth: 1,
    gap: 6,
  },
  moreButtonText: {
    fontSize: 12,
    fontWeight: '500',
  },
  modalContainer: {
    flex: 1,
  },
  modalHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 20,
    paddingTop: 60,
    borderBottomWidth: 1,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
  },
  closeButton: {
    padding: 4,
  },
  modalContent: {
    padding: 16,
  },
  styleCard: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: 16,
    marginBottom: 12,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: 'transparent',
  },
  styleIcon: {
    width: 48,
    height: 48,
    borderRadius: 24,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 16,
  },
  styleInfo: {
    flex: 1,
  },
  styleName: {
    fontSize: 16,
    fontWeight: '600',
    marginBottom: 4,
  },
  styleDescription: {
    fontSize: 14,
    marginBottom: 8,
  },
  keywordsContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
  },
  keywordTag: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 12,
  },
  keywordText: {
    fontSize: 11,
    fontWeight: '500',
  },
  selectedIndicator: {
    marginLeft: 12,
  },
});

export default StyleSelector;