import { notifications } from '@mantine/notifications'

export const notifySuccess = (message, title) => notifications.show({ color: 'brand', title, message, autoClose: 3500 })
export const notifyError = (error, title = "That didn't work") =>
  notifications.show({ color: 'red', title, message: error?.message || String(error), autoClose: 6000 })
