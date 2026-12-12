import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Briefcase, ExternalLink, MapPin, Plus } from 'lucide-react';
import { fetchJobSearch, searchIndianLocations } from '../api';

const INITIAL_FILTERS = {
  q: '',
  location: '',
  radius_km: '25',
  days_old: '30',
  employment_type: 'all',
  minimum_salary: ''
};

const SALARY_OPTIONS = [
  { value: '', label: 'Any salary' },
  { value: '300000', label: '₹300,000 and above' },
  { value: '500000', label: '₹500,000 and above' },
  { value: '1000000', label: '₹1,000,000 and above' },
  { value: '1500000', label: '₹1,500,000 and above' },
  { value: '2000000', label: '₹2,000,000 and above' },
  { value: '3000000', label: '₹3,000,000 and above' }
];

function uniqueOptions(values) {
  const seen = new Set();
  return values.filter((value) => {
    if (typeof value !== 'string' || !value.trim()) return false;
    const key = value.trim().toLocaleLowerCase();
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

function getLinkedInSearchUrl(filters) {
  const params = new URLSearchParams();
  if (filters.q) params.set('keywords', filters.q);
  if (filters.location) params.set('location', filters.location);
  if (filters.location) params.set('distance', filters.radius_km);
  return `https://www.linkedin.com/jobs/search/?${params.toString()}`;
}

function getNaukriSearchUrl(filters) {
  const slug = (value) => value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');
  const keywords = slug(filters.q);
  const location = slug(filters.location);
  if (keywords && location) return `https://www.naukri.com/${keywords}-jobs-in-${location}`;
  if (keywords) return `https://www.naukri.com/${keywords}-jobs`;
  if (location) return `https://www.naukri.com/jobs-in-${location}`;
  return 'https://www.naukri.com/';
}

function formatPostedDate(value) {
  if (!value) return 'Date not provided';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Date not provided' : `Posted ${date.toLocaleDateString()}`;
}

function statusLabel(status) {
  if (status === 'configuration_required') return 'Setup required';
  if (status === 'not_ingested') return 'Feed not synced';
  if (status === 'unavailable' || status === 'failed' || status === 'degraded') return 'Temporarily unavailable';
  if (status === 'stale') return 'Feed is stale';
  if (status === 'syncing') return 'Syncing';
  return 'Connected';
}

export default function JobsDiscoverySection({
  applications,
  applicationsLoading,
  onTrackJob,
  savingApplication,
  user,
  roleOptions
}) {
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [searchResult, setSearchResult] = useState(null);
  const [availableJobs, setAvailableJobs] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [locationStatus, setLocationStatus] = useState('detecting');
  const [locationInput, setLocationInput] = useState('');
  const [selectedLocationLabel, setSelectedLocationLabel] = useState('');
  const [locationSuggestions, setLocationSuggestions] = useState([]);
  const [locationSearchLoading, setLocationSearchLoading] = useState(false);
  const [locationSearchError, setLocationSearchError] = useState('');
  const manualLocationSelection = useRef(false);

  const jobTitles = useMemo(() => uniqueOptions([
    ...(roleOptions || []).map((role) => role.title),
    ...(availableJobs || []).map((job) => job.title)
  ]), [availableJobs, roleOptions]);

  useEffect(() => {
    let active = true;
    if (!navigator.geolocation) {
      setLocationStatus('unavailable');
      return () => { active = false; };
    }

    navigator.geolocation.getCurrentPosition(async ({ coords }) => {
      try {
        const params = new URLSearchParams({
          format: 'jsonv2',
          lat: coords.latitude.toFixed(2),
          lon: coords.longitude.toFixed(2),
          zoom: '10',
          addressdetails: '1'
        });
        const response = await fetch(`https://nominatim.openstreetmap.org/reverse?${params}`);
        if (!response.ok) {
          throw new Error(`Location lookup returned HTTP ${response.status}.`);
        }
        const result = await response.json();
        const address = result.address || {};
        const countryCode = typeof address.country_code === 'string'
          ? address.country_code.toLowerCase()
          : '';
        if (countryCode !== 'in') {
          if (active && !manualLocationSelection.current) setLocationStatus('outside_india');
          return;
        }
        const city = [
          address.city,
          address.town,
          address.village,
          address.municipality,
          address.city_district,
          address.county
        ].find((value) => typeof value === 'string' && value.trim());
        if (!city) throw new Error('The location lookup did not return a nearby city.');
        if (active && !manualLocationSelection.current) {
          setFilters((current) => ({ ...current, location: city.trim() }));
          setLocationInput(city.trim());
          setSelectedLocationLabel(city.trim());
          setLocationStatus('detected');
        }
      } catch (locationError) {
        console.warn('Could not resolve the approximate device location:', locationError);
        if (active && !manualLocationSelection.current) setLocationStatus('lookup_failed');
      }
    }, (locationError) => {
      if (!active || manualLocationSelection.current) return;
      setLocationStatus(locationError.code === 1 ? 'permission_denied' : 'unavailable');
    }, {
      enableHighAccuracy: false,
      maximumAge: 15 * 60 * 1000,
      timeout: 10000
    });

    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    const query = locationInput.trim();
    if (query.length < 2 || query === selectedLocationLabel) {
      setLocationSuggestions([]);
      setLocationSearchError('');
      setLocationSearchLoading(false);
      return () => { active = false; };
    }

    const timeout = setTimeout(() => {
      setLocationSearchLoading(true);
      setLocationSearchError('');
      searchIndianLocations(query)
        .then((result) => {
          if (active) setLocationSuggestions(result.locations || []);
        })
        .catch((searchError) => {
          if (active) {
            setLocationSuggestions([]);
            setLocationSearchError(searchError.message || 'Could not search Indian locations.');
          }
        })
        .finally(() => {
          if (active) setLocationSearchLoading(false);
        });
    }, 300);
    return () => {
      active = false;
      clearTimeout(timeout);
    };
  }, [locationInput, selectedLocationLabel]);

  useEffect(() => {
    let active = true;
    const timeout = setTimeout(() => {
      setLoading(true);
      setError('');
      fetchJobSearch(filters)
        .then((result) => {
          if (active) {
            setSearchResult(result);
            setAvailableJobs((current) => current || result.jobs || []);
          }
        })
        .catch((fetchError) => {
          if (active) setError(fetchError.message || 'Could not search job sources.');
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, 250);
    return () => {
      active = false;
      clearTimeout(timeout);
    };
  }, [filters]);

  return (
    <section className="glass-card" style={{ padding: '24px' }}>
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'flex-start',
        gap: '16px',
        flexWrap: 'wrap'
      }}>
        <div>
          <h3 style={{ color: 'var(--text-main)', fontSize: '19px', fontWeight: 800, margin: 0 }}>
            Job discovery · India and remote
          </h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '12px', lineHeight: 1.6, margin: '6px 0 0' }}>
            Choose from available roles and locations. Matching listings and their details load automatically;
            applications always open on the original source.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <a
            href={getLinkedInSearchUrl(filters)}
            target="_blank"
            rel="noreferrer"
            className="job-portal-link"
          >
            Search LinkedIn <ExternalLink size={13} />
          </a>
          <a
            href={getNaukriSearchUrl(filters)}
            target="_blank"
            rel="noreferrer"
            className="job-portal-link"
          >
            Search Naukri <ExternalLink size={13} />
          </a>
        </div>
      </div>

      <div className="job-search-filters">
        <label>
          <span>Role</span>
          <select
            aria-label="Role"
            value={filters.q}
            onChange={(event) => setFilters((current) => ({ ...current, q: event.target.value }))}
          >
            <option value="">Any role</option>
            {jobTitles.map((title) => <option key={title} value={title}>{title}</option>)}
          </select>
          {jobTitles.length === 0 && <small>Role options load from connected job data.</small>}
        </label>
        <div className="job-location-field">
          <label htmlFor="indian-location-search">Location (India only)</label>
          <div className="job-location-autocomplete">
            <input
              id="indian-location-search"
              type="search"
              role="combobox"
              aria-label="Search Indian locations"
              aria-autocomplete="list"
              aria-expanded={locationSuggestions.length > 0}
              aria-controls="indian-location-options"
              value={locationInput}
              placeholder="Search city, district, or state"
              onChange={(event) => {
                manualLocationSelection.current = true;
                setLocationInput(event.target.value);
                setSelectedLocationLabel('');
                setLocationSuggestions([]);
                setLocationStatus('manual_search');
                setFilters((current) => ({ ...current, location: '' }));
              }}
            />
            {locationSearchLoading && <small role="status">Searching Indian locations…</small>}
            {locationSuggestions.length > 0 && (
              <div id="indian-location-options" className="job-location-suggestions" role="listbox">
                {locationSuggestions.map((suggestion) => (
                  <button
                    key={`${suggestion.location}:${suggestion.label}`}
                    type="button"
                    role="option"
                    aria-selected={filters.location === suggestion.location}
                    onClick={() => {
                      manualLocationSelection.current = true;
                      setFilters((current) => ({ ...current, location: suggestion.location }));
                      setLocationInput(suggestion.label);
                      setSelectedLocationLabel(suggestion.label);
                      setLocationSuggestions([]);
                      setLocationStatus('manual_selected');
                    }}
                  >
                    {suggestion.label}
                  </button>
                ))}
              </div>
            )}
          </div>
          <small>Type at least two characters and choose an Indian result.</small>
          {locationSearchError && <small role="alert" className="job-location-error">{locationSearchError}</small>}
        </div>
        <label>
          <span>Radius</span>
          <select
            aria-label="Search radius"
            disabled={!filters.location}
            value={filters.radius_km}
            onChange={(event) => setFilters((current) => ({ ...current, radius_km: event.target.value }))}
          >
            {[5, 10, 25, 50, 100].map((distance) => (
              <option key={distance} value={distance}>{distance} km</option>
            ))}
          </select>
        </label>
        <label>
          <span>Posted within</span>
          <select
            aria-label="Posted within"
            value={filters.days_old}
            onChange={(event) => setFilters((current) => ({ ...current, days_old: event.target.value }))}
          >
            <option value="1">24 hours</option>
            <option value="7">7 days</option>
            <option value="14">14 days</option>
            <option value="30">30 days</option>
            <option value="90">90 days</option>
          </select>
        </label>
        <label>
          <span>Work type</span>
          <select
            aria-label="Work type"
            value={filters.employment_type}
            onChange={(event) => setFilters((current) => ({ ...current, employment_type: event.target.value }))}
          >
            <option value="all">Any type</option>
            <option value="full_time">Full-time</option>
            <option value="part_time">Part-time</option>
            <option value="contract">Contract</option>
          </select>
        </label>
        <label>
          <span>Minimum salary (INR)</span>
          <select
            aria-label="Minimum salary in INR"
            value={filters.minimum_salary}
            onChange={(event) => setFilters((current) => ({ ...current, minimum_salary: event.target.value }))}
          >
            {SALARY_OPTIONS.map((option) => (
              <option key={option.value || 'any'} value={option.value}>{option.label}</option>
            ))}
          </select>
          <small>Filter applies to Adzuna only.</small>
        </label>
      </div>

      <p style={{ color: 'var(--text-dim)', fontSize: '11px', margin: '10px 0 0' }}>
        {locationStatus === 'detecting'
          ? 'Allow location in your browser prompt to auto-select your city, or search for an Indian location below. '
          : locationStatus === 'detected'
            ? `Nearby city detected: ${filters.location}. `
            : locationStatus === 'manual_selected'
              ? `Selected Indian location: ${filters.location}. `
              : locationStatus === 'manual_search'
                ? 'Choose a suggestion to apply an Indian city, district, or state. '
            : locationStatus === 'outside_india'
              ? 'Your detected location is outside India; showing Indian listings only. Choose an Indian location to search nearby. '
            : locationStatus === 'permission_denied'
              ? 'Location permission was denied; showing Indian listings across available locations. '
              : locationStatus === 'lookup_failed'
                ? 'Could not resolve your city; showing Indian listings across available locations. '
                : 'Device location is unavailable; showing Indian listings across available locations. '}
        Approximate coordinates (rounded to about 1 km) are sent to OpenStreetMap for city lookup; typed place searches
        go to Geoapify with an India-only filter. The selected city is sent to Adzuna when configured.{' '}
        <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">
          © OpenStreetMap contributors
        </a>
        . LinkedIn and Naukri links open their own search pages; CareerTwinX does not scrape those sites.
      </p>

      {searchResult?.sources && (
        <div className="job-source-statuses" aria-label="Job data source status">
          {searchResult.sources.map((source) => (
            <div key={source.provider} className="job-source-status">
              <strong>{source.name}</strong>
              <span>{statusLabel(source.status)}</span>
              {source.message && <small>{source.message}</small>}
            </div>
          ))}
        </div>
      )}

      {error && <p role="alert" className="job-search-error">{error}</p>}
      {loading && <p role="status" style={{ color: 'var(--text-muted)', marginTop: '18px' }}>Searching connected job sources…</p>}
      {!loading && !error && searchResult?.jobs?.length === 0 && (
        <div className="job-search-empty">
          <MapPin size={20} />
          <strong>No matching listings from connected feeds.</strong>
          <span>
            Configure the Adzuna API keys for location-radius results, or use the LinkedIn/Naukri search links above.
          </span>
        </div>
      )}

      {!loading && !error && searchResult?.jobs?.length > 0 && (
        <div className="job-search-results">
          <div className="job-search-results-heading">
            <strong>{searchResult.count} matching listings</strong>
            <span>Apply links go to the original provider.</span>
          </div>
          <div className="job-results-grid">
            {searchResult.jobs.map((job) => {
              const isTracked = applications.some((application) =>
                application.source_provider === job.source_provider
                && application.source_job_id === String(job.id)
              );
              return (
                <article key={`${job.source_provider}:${job.id}`} className="glass-panel job-result-card">
                  <div className="job-result-meta">
                    <span>{job.source_name}</span>
                    <time>{formatPostedDate(job.published_at)}</time>
                  </div>
                  <h4>{job.title}</h4>
                  <div className="job-result-company">{job.company_name}</div>
                  <div className="job-result-location">
                    <MapPin size={13} /> {job.location}
                    {job.employment_type && ` · ${job.employment_type}`}
                  </div>
                  {job.description && <p>{job.description}</p>}
                  <div className="job-result-actions">
                    <a href={job.source_url} target="_blank" rel="noreferrer">
                      Apply on {job.source_name} <ExternalLink size={13} />
                    </a>
                    <button
                      type="button"
                      disabled={isTracked || savingApplication || (user && applicationsLoading)}
                      onClick={() => onTrackJob({
                        source_provider: job.source_provider,
                        source_job_id: String(job.id),
                        title: job.title,
                        company_name: job.company_name,
                        location: job.location,
                        source_url: job.source_url,
                        status: 'saved'
                      })}
                    >
                      <Plus size={13} /> {isTracked ? 'Tracked' : user ? 'Track' : 'Sign in to track'}
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      )}
      <div style={{ color: 'var(--text-dim)', fontSize: '11px', marginTop: '12px', display: 'flex', gap: '6px' }}>
        <Briefcase size={13} />
        Adzuna and Jobicy listings are attributed. Availability and freshness vary by provider; LinkedIn/Naukri are
        outbound search shortcuts, not imported feeds.
      </div>
    </section>
  );
}
