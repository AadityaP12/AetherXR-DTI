import React, { useState } from 'react';
import './ResourcesSection.css';

const ResourcesSection = ({ onClose, defaultCategory = 'all' }) => {
  const [selectedCategory, setSelectedCategory] = useState(defaultCategory);
  const [searchTerm, setSearchTerm] = useState('');
  
  const categories = [
    { id: 'all', name: 'All Resources' },
    { id: 'crisis', name: 'Crisis Support' },
    { id: 'anxiety', name: 'Anxiety' },
    { id: 'depression', name: 'Depression' },
    { id: 'sleep', name: 'Sleep' },
    { id: 'mindfulness', name: 'Mindfulness' },
    { id: 'stress', name: 'Stress Management' }
  ];
  
  const resources = [
    {
      id: 1,
      title: 'National Suicide Prevention Lifeline',
      description: '24/7, free and confidential support for people in distress, prevention and crisis resources.',
      phone: '1-800-273-8255',
      website: 'https://suicidepreventionlifeline.org',
      categories: ['crisis'],
      featured: true
    },
    {
      id: 2,
      title: 'Crisis Text Line',
      description: 'Text HOME to 741741 to connect with a Crisis Counselor. Free 24/7 support.',
      phone: 'Text HOME to 741741',
      website: 'https://www.crisistextline.org',
      categories: ['crisis'],
      featured: true
    },
    {
      id: 3,
      title: 'SAMHSA National Helpline',
      description: 'Treatment referral and information service for individuals facing mental health or substance use disorders.',
      phone: '1-800-662-4357',
      website: 'https://www.samhsa.gov/find-help/national-helpline',
      categories: ['crisis', 'depression', 'anxiety'],
      featured: false
    },
    {
      id: 4,
      title: 'Anxiety and Depression Association of America',
      description: 'Information on anxiety, depression and related disorders, with resources for finding help.',
      website: 'https://adaa.org',
      categories: ['anxiety', 'depression'],
      featured: false
    },
    {
      id: 5,
      title: 'Headspace',
      description: 'Meditation and mindfulness app to help with stress, focus, and sleep.',
      website: 'https://www.headspace.com',
      categories: ['mindfulness', 'stress', 'sleep'],
      featured: false
    },
    {
      id: 6,
      title: 'Sleep Foundation',
      description: 'Information about sleep health, sleep disorders, and sleep products.',
      website: 'https://www.sleepfoundation.org',
      categories: ['sleep'],
      featured: false
    },
    {
      id: 7,
      title: 'Calm',
      description: 'App for meditation, sleep stories, breathing programs, relaxing music, and more.',
      website: 'https://www.calm.com',
      categories: ['mindfulness', 'stress', 'sleep'],
      featured: false
    },
    {
      id: 8,
      title: 'MentalHealth.gov',
      description: 'Information and resources on mental health conditions and disorders.',
      website: 'https://www.mentalhealth.gov',
      categories: ['anxiety', 'depression', 'stress'],
      featured: false
    },
    {
      id: 9,
      title: 'Mind',
      description: 'Advice and support to empower anyone experiencing a mental health problem.',
      website: 'https://www.mind.org.uk',
      categories: ['anxiety', 'depression', 'stress'],
      featured: false
    },
    {
      id: 10,
      title: 'The Sleep Doctor',
      description: 'Expert advice on sleep health and sleep disorders.',
      website: 'https://thesleepdoctor.com',
      categories: ['sleep'],
      featured: false
    }
  ];

  const filteredResources = resources.filter(resource => {
    const matchesCategory = selectedCategory === 'all' || resource.categories.includes(selectedCategory);
    const matchesSearch = resource.title.toLowerCase().includes(searchTerm.toLowerCase()) || 
                          resource.description.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  // Sort featured resources first
  const sortedResources = [...filteredResources].sort((a, b) => {
    if (a.featured && !b.featured) return -1;
    if (!a.featured && b.featured) return 1;
    return 0;
  });

  return (
    <div className="resources-section">
      
<div className="resources-header">
  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
    <h2>Mental Health Resources</h2>
    <button 
      onClick={onClose} 
      style={{ 
        background: 'none', 
        border: 'none', 
        fontSize: '24px', 
        cursor: 'pointer',
        color: 'var(--primary-color)'
      }}
      aria-label="Close resources"
    >
      ×
    </button>
  </div>
  <p className="resources-intro">
    Find support, information, and tools to help with your mental health journey.
    If you're experiencing a crisis, please contact emergency services or a crisis helpline immediately.
  </p>
</div>
      
      <div className="resources-filters">
        <div className="category-tabs">
          {categories.map(category => (
            <button
              key={category.id}
              className={`category-tab ${selectedCategory === category.id ? 'active' : ''}`}
              onClick={() => setSelectedCategory(category.id)}
            >
              {category.name}
            </button>
          ))}
        </div>
        
        <div className="search-container">
          <input
            type="text"
            placeholder="Search resources..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="search-input"
          />
          {searchTerm && (
            <button 
              className="clear-search" 
              onClick={() => setSearchTerm('')}
              aria-label="Clear search"
            >
              ×
            </button>
          )}
        </div>
      </div>
      
      <div className="resources-grid">
        {sortedResources.length > 0 ? (
          sortedResources.map(resource => (
            <div 
              key={resource.id}
              className={`resource-card ${resource.featured ? 'featured' : ''}`}
            >
              
              <h3 className="resource-title">{resource.title}</h3>
              <p className="resource-description">{resource.description}</p>
              
              <div className="resource-details">
                {resource.phone && (
                  <div className="resource-contact">
                    <span className="contact-label">Phone:</span>
                    <span className="contact-value">{resource.phone}</span>
                  </div>
                )}
                
                <div className="resource-website">
                  <a 
                    href={resource.website} 
                    target="_blank" 
                    rel="noopener noreferrer"
                    className="website-link"
                  >
                    Visit Website
                  </a>
                </div>
              </div>
              
              <div className="resource-categories">
                {resource.categories.map(cat => (
                  <span 
                    key={cat} 
                    className="category-tag"
                    onClick={() => setSelectedCategory(cat)}
                  >
                    {categories.find(c => c.id === cat)?.name}
                  </span>
                ))}
              </div>
            </div>
          ))
        ) : (
          <div className="no-resources">
            <p>No resources found matching your criteria. Try changing your search or category filter.</p>
          </div>
        )}
      </div>
      
      <div className="disclaimer">
        <p>
          These resources are provided for informational purposes only and are not a substitute 
          for professional medical advice, diagnosis, or treatment. Always seek the advice of 
          your physician or other qualified health provider with any questions you may have.
        </p>
      </div>
    </div>
  );
};

export default ResourcesSection;