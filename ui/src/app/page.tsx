/**
 * Main Dashboard Page
 */

'use client';

import { useQuery } from 'react-query';
import { apiClient } from '@/lib/api-client';
import { DashboardStats } from '@/components/dashboard-stats';
import { RecentItems } from '@/components/recent-items';
import { ActiveFilters } from '@/components/active-filters';
import { RecentMatches } from '@/components/recent-matches';
import { LoadingSpinner } from '@/components/ui/loading-spinner';
import { ErrorMessage } from '@/components/ui/error-message';

export default function HomePage() {
  const { data: status, isLoading: statusLoading, error: statusError } = useQuery(
    'system-status',
    () => apiClient.getSystemStatus(),
    { refetchInterval: 30000 } // Refetch every 30 seconds
  );

  const { data: items, isLoading: itemsLoading } = useQuery(
    'recent-items',
    () => apiClient.getItems({ limit: 10, sort_by: 'timestamp', sort_order: 'desc' }),
    { refetchInterval: 60000 } // Refetch every minute
  );

  const { data: filters, isLoading: filtersLoading } = useQuery(
    'active-filters',
    () => apiClient.getFilters({ is_active: true, limit: 5 }),
    { refetchInterval: 60000 }
  );

  const { data: matches, isLoading: matchesLoading } = useQuery(
    'recent-matches',
    () => apiClient.getMatches({ limit: 10 }),
    { refetchInterval: 30000 }
  );

  if (statusLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (statusError) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4">
        <ErrorMessage 
          title="Failed to load dashboard"
          message="Unable to connect to the backend API. Please check if the server is running."
        />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-600 mt-2">
            Monitor your web scraping system and manage filters
          </p>
        </div>

        {/* Status Warning */}
        {status && !status.database_connected && (
          <div className="mb-6 bg-red-50 border border-red-200 rounded-md p-4">
            <div className="flex">
              <div className="flex-shrink-0">
                <svg
                  className="h-5 w-5 text-red-400"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path
                    fillRule="evenodd"
                    d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
                    clipRule="evenodd"
                  />
                </svg>
              </div>
              <div className="ml-3">
                <h3 className="text-sm font-medium text-red-800">
                  Database Connection Issue
                </h3>
                <div className="mt-2 text-sm text-red-700">
                  <p>
                    The system cannot connect to the database. Some features may be unavailable.
                  </p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Stats Cards */}
        <div className="mb-8">
          <DashboardStats status={status} />
        </div>

        {/* Main Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Left Column */}
          <div className="space-y-8">
            <RecentItems 
              items={items?.items} 
              loading={itemsLoading}
            />
            <ActiveFilters 
              filters={filters} 
              loading={filtersLoading}
            />
          </div>

          {/* Right Column */}
          <div className="space-y-8">
            <RecentMatches 
              matches={matches} 
              loading={matchesLoading}
            />
          </div>
        </div>

        {/* Footer */}
        <div className="mt-12 border-t border-gray-200 pt-8">
          <div className="text-center text-sm text-gray-500">
            <p>Generic Web Scraper v{status?.version || '1.0.0'}</p>
            <p className="mt-1">
              Status: {status?.status === 'running' ? (
                <span className="text-green-600 font-medium">Online</span>
              ) : (
                <span className="text-red-600 font-medium">Offline</span>
              )}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}