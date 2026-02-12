// Notifications Panel Component
import { Fragment, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Menu, Transition } from '@headlessui/react';
import {
  BellIcon,
  CheckIcon,
  DocumentTextIcon,
  ExclamationTriangleIcon,
  ClockIcon,
  XMarkIcon,
} from '@heroicons/react/24/outline';
import { BellIcon as BellIconSolid } from '@heroicons/react/24/solid';
import { notificationsApi } from '@/services/api';
import { Notification } from '@/types';
import { formatDistanceToNow } from 'date-fns';

const notificationIcons = {
  expiry_warning: ExclamationTriangleIcon,
  expiry_critical: ExclamationTriangleIcon,
  document_expired: XMarkIcon,
  renewal_reminder: ClockIcon,
  document_updated: DocumentTextIcon,
  default: BellIcon,
};

const notificationColors = {
  expiry_warning: 'text-amber-500 bg-amber-100',
  expiry_critical: 'text-red-500 bg-red-100',
  document_expired: 'text-red-600 bg-red-100',
  renewal_reminder: 'text-blue-500 bg-blue-100',
  document_updated: 'text-green-500 bg-green-100',
  default: 'text-gray-500 bg-gray-100',
};

export default function NotificationsPanel() {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchNotifications();
    // Poll for new notifications every minute
    const interval = setInterval(fetchUnreadCount, 60000);
    return () => clearInterval(interval);
  }, []);

  const fetchNotifications = async () => {
    setLoading(true);
    try {
      const response = await notificationsApi.getAll({ page_size: 10 });
      setNotifications(response.items);
      setUnreadCount(response.unread_count);
    } catch (error) {
      console.error('Failed to fetch notifications:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchUnreadCount = async () => {
    try {
      const count = await notificationsApi.getUnreadCount();
      setUnreadCount(count);
    } catch (error) {
      console.error('Failed to fetch unread count:', error);
    }
  };

  const markAsRead = async (id: number) => {
    try {
      await notificationsApi.markAsRead(id);
      setNotifications(notifications.map((n) =>
        n.id === id ? { ...n, is_read: true, read_at: new Date().toISOString() } : n
      ));
      setUnreadCount(Math.max(0, unreadCount - 1));
    } catch (error) {
      console.error('Failed to mark as read:', error);
    }
  };

  const markAllAsRead = async () => {
    try {
      await notificationsApi.markAllAsRead();
      setNotifications(notifications.map((n) => ({
        ...n,
        is_read: true,
        read_at: new Date().toISOString(),
      })));
      setUnreadCount(0);
    } catch (error) {
      console.error('Failed to mark all as read:', error);
    }
  };

  const getIcon = (type: string) => {
    return notificationIcons[type as keyof typeof notificationIcons] || notificationIcons.default;
  };

  const getColor = (type: string) => {
    return notificationColors[type as keyof typeof notificationColors] || notificationColors.default;
  };

  return (
    <Menu as="div" className="relative">
      <Menu.Button className="relative -m-2.5 p-2.5 text-gray-400 hover:text-gray-500">
        {unreadCount > 0 ? (
          <>
            <BellIconSolid className="h-6 w-6 text-primary-600" />
            <span className="absolute -top-1 -right-1 h-5 w-5 rounded-full bg-red-500 text-xs font-medium text-white flex items-center justify-center">
              {unreadCount > 9 ? '9+' : unreadCount}
            </span>
          </>
        ) : (
          <BellIcon className="h-6 w-6" />
        )}
      </Menu.Button>

      <Transition
        as={Fragment}
        enter="transition ease-out duration-100"
        enterFrom="transform opacity-0 scale-95"
        enterTo="transform opacity-100 scale-100"
        leave="transition ease-in duration-75"
        leaveFrom="transform opacity-100 scale-100"
        leaveTo="transform opacity-0 scale-95"
      >
        <Menu.Items className="absolute right-0 z-10 mt-2.5 w-96 origin-top-right rounded-lg bg-white shadow-lg ring-1 ring-black ring-opacity-5 focus:outline-none">
          {/* Header */}
          <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
            <h3 className="text-sm font-semibold text-gray-900">Notifications</h3>
            {unreadCount > 0 && (
              <button
                onClick={markAllAsRead}
                className="text-xs text-primary-600 hover:text-primary-700 font-medium"
              >
                Mark all as read
              </button>
            )}
          </div>

          {/* Notifications List */}
          <div className="max-h-96 overflow-y-auto">
            {loading ? (
              <div className="px-4 py-8 text-center text-gray-500 text-sm">
                Loading...
              </div>
            ) : notifications.length === 0 ? (
              <div className="px-4 py-8 text-center">
                <BellIcon className="h-8 w-8 text-gray-300 mx-auto mb-2" />
                <p className="text-sm text-gray-500">No notifications</p>
              </div>
            ) : (
              <div className="divide-y divide-gray-100">
                {notifications.map((notification) => {
                  const Icon = getIcon(notification.notification_type);
                  const colorClass = getColor(notification.notification_type);
                  
                  return (
                    <Menu.Item key={notification.id}>
                      {({ active }) => (
                        <div
                          className={`px-4 py-3 cursor-pointer ${
                            active ? 'bg-gray-50' : ''
                          } ${!notification.is_read ? 'bg-primary-50/50' : ''}`}
                          onClick={() => !notification.is_read && markAsRead(notification.id)}
                        >
                          <div className="flex gap-3">
                            <div className={`flex-shrink-0 h-8 w-8 rounded-full flex items-center justify-center ${colorClass}`}>
                              <Icon className="h-4 w-4" />
                            </div>
                            <div className="flex-1 min-w-0">
                              <p className={`text-sm ${!notification.is_read ? 'font-semibold' : 'font-medium'} text-gray-900`}>
                                {notification.title}
                              </p>
                              <p className="text-sm text-gray-500 line-clamp-2">
                                {notification.message}
                              </p>
                              <div className="mt-1 flex items-center gap-2">
                                <span className="text-xs text-gray-400">
                                  {formatDistanceToNow(new Date(notification.created_at), { addSuffix: true })}
                                </span>
                                {notification.document_id && (
                                  <Link
                                    to={`/documents/${notification.document_id}`}
                                    className="text-xs text-primary-600 hover:text-primary-700"
                                    onClick={(e) => e.stopPropagation()}
                                  >
                                    View Document
                                  </Link>
                                )}
                              </div>
                            </div>
                            {!notification.is_read && (
                              <div className="flex-shrink-0">
                                <span className="h-2 w-2 rounded-full bg-primary-600 block" />
                              </div>
                            )}
                          </div>
                        </div>
                      )}
                    </Menu.Item>
                  );
                })}
              </div>
            )}
          </div>

          {/* Footer */}
          {notifications.length > 0 && (
            <div className="border-t border-gray-100 px-4 py-3">
              <Link
                to="/notifications"
                className="text-sm text-primary-600 hover:text-primary-700 font-medium flex items-center justify-center"
              >
                <CheckIcon className="h-4 w-4 mr-1" />
                View all notifications
              </Link>
            </div>
          )}
        </Menu.Items>
      </Transition>
    </Menu>
  );
}
