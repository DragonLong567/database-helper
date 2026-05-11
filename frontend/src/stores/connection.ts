import { defineStore } from 'pinia'
import { ref } from 'vue'
import { connectionApi, Connection } from '@/api/connection'

export const useConnectionStore = defineStore('connection', () => {
  const connections = ref<Connection[]>([])
  const currentConnection = ref<Connection | null>(null)
  const loading = ref(false)

  const fetchConnections = async () => {
    loading.value = true
    try {
      const response = await connectionApi.list()
      connections.value = response.data
    } catch (error) {
      console.error('Failed to fetch connections:', error)
    } finally {
      loading.value = false
    }
  }

  const setCurrentConnection = (connection: Connection | null) => {
    currentConnection.value = connection
  }

  return {
    connections,
    currentConnection,
    loading,
    fetchConnections,
    setCurrentConnection,
  }
})