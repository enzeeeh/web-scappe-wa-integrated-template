/**
 * Settings Page - Filter Management
 */

'use client';

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { apiClient } from '@/lib/api-client';
import { FilterForm } from '@/components/filter-form';
import { FilterList } from '@/components/filter-list';
import { LoadingSpinner } from '@/components/ui/loading-spinner';
import { ErrorMessage } from '@/components/ui/error-message';
import { UserFilterCreate, UserFilter } from '@/types';
import toast from 'react-hot-toast';

export default function SettingsPage() {
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [editingFilter, setEditingFilter] = useState<UserFilter | null>(null);
  const queryClient = useQueryClient();

  // Fetch filters
  const {
    data: filters,
    isLoading,
    error,
    refetch,
  } = useQuery('filters', () => apiClient.getFilters());

  // Create filter mutation
  const createFilterMutation = useMutation(
    (data: UserFilterCreate) => apiClient.createFilter(data),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('filters');
        setShowCreateForm(false);
        toast.success('Filter created successfully!');
      },
      onError: (error: any) => {
        toast.error(`Failed to create filter: ${error.message}`);
      },
    }
  );

  // Update filter mutation
  const updateFilterMutation = useMutation(
    ({ id, data }: { id: number; data: any }) => apiClient.updateFilter(id, data),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('filters');
        setEditingFilter(null);
        toast.success('Filter updated successfully!');
      },
      onError: (error: any) => {
        toast.error(`Failed to update filter: ${error.message}`);
      },
    }
  );

  // Delete filter mutation
  const deleteFilterMutation = useMutation(
    (id: number) => apiClient.deleteFilter(id),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('filters');
        toast.success('Filter deleted successfully!');
      },
      onError: (error: any) => {
        toast.error(`Failed to delete filter: ${error.message}`);
      },
    }
  );

  const handleCreateFilter = (data: UserFilterCreate) => {
    createFilterMutation.mutate(data);
  };

  const handleUpdateFilter = (data: any) => {
    if (editingFilter) {
      updateFilterMutation.mutate({ id: editingFilter.id, data });
    }
  };

  const handleDeleteFilter = (id: number) => {
    if (confirm('Are you sure you want to delete this filter?')) {
      deleteFilterMutation.mutate(id);
    }
  };

  const handleEditFilter = (filter: UserFilter) => {
    setEditingFilter(filter);
    setShowCreateForm(false);
  };

  const handleCancelEdit = () => {
    setEditingFilter(null);
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <LoadingSpinner size="lg" message="Loading filters..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
        <ErrorMessage
          title="Failed to load filters"
          message="Unable to fetch filters from the server. Please try again."
          onRetry={refetch}
        />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex justify-between items-center">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Filter Settings</h1>
              <p className="text-gray-600 mt-2">
                Create and manage your notification filters
              </p>
            </div>
            <button
              onClick={() => {
                setShowCreateForm(!showCreateForm);
                setEditingFilter(null);
              }}
              className="bg-primary-600 text-white px-6 py-2 rounded-lg hover:bg-primary-700 transition-colors"
            >
              {showCreateForm ? 'Cancel' : 'Create Filter'}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Filter Form */}
          <div>
            {(showCreateForm || editingFilter) && (
              <div className="bg-white rounded-lg shadow-sm border border-gray-200">
                <div className="p-6 border-b border-gray-200">
                  <h2 className="text-xl font-semibold text-gray-900">
                    {editingFilter ? 'Edit Filter' : 'Create New Filter'}
                  </h2>
                </div>
                <div className="p-6">
                  <FilterForm
                    initialData={editingFilter}
                    onSubmit={editingFilter ? handleUpdateFilter : handleCreateFilter}
                    onCancel={editingFilter ? handleCancelEdit : () => setShowCreateForm(false)}
                    isLoading={
                      createFilterMutation.isLoading || updateFilterMutation.isLoading
                    }
                  />
                </div>
              </div>
            )}

            {!showCreateForm && !editingFilter && (
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <div className="text-center py-12">
                  <svg
                    className="mx-auto h-12 w-12 text-gray-400"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth="2"
                      d="M12 6v6m0 0v6m0-6h6m-6 0H6"
                    />
                  </svg>
                  <h3 className="mt-2 text-sm font-medium text-gray-900">No filter selected</h3>
                  <p className="mt-1 text-sm text-gray-500">
                    Create a new filter or select an existing one to edit.
                  </p>
                </div>
              </div>
            )}
          </div>

          {/* Filter List */}
          <div>
            <div className="bg-white rounded-lg shadow-sm border border-gray-200">
              <div className="p-6 border-b border-gray-200">
                <h2 className="text-xl font-semibold text-gray-900">
                  Your Filters ({filters?.length || 0})
                </h2>
              </div>
              <div className="p-6">
                <FilterList
                  filters={filters || []}
                  onEdit={handleEditFilter}
                  onDelete={handleDeleteFilter}
                  isDeleting={deleteFilterMutation.isLoading}
                />
              </div>
            </div>
          </div>
        </div>

        {/* Help Section */}
        <div className="mt-12 bg-blue-50 border border-blue-200 rounded-lg p-6">
          <h3 className="text-lg font-medium text-blue-900 mb-4">How Filters Work</h3>
          <div className="text-sm text-blue-800 space-y-2">
            <p>
              • <strong>Field:</strong> Choose which data field to filter on (title, price, category, etc.)
            </p>
            <p>
              • <strong>Operator:</strong> Select how to compare values (equals, greater than, contains, etc.)
            </p>
            <p>
              • <strong>Value:</strong> Enter the value to match against
            </p>
            <p>
              • <strong>Logic:</strong> Use AND to match all rules, OR to match any rule
            </p>
            <p>
              • When a scraped item matches your filter, you'll receive a WhatsApp notification
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}