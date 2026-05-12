<template>
  <div class="connection-manage">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>数据库连接管理</span>
          <el-button type="primary" @click="showCreateDialog">
            <el-icon><Plus /></el-icon>
            新建连接
          </el-button>
        </div>
      </template>

      <el-table :data="connections" v-loading="loading" stripe>
        <el-table-column prop="name" label="名称" width="150" />
        <el-table-column prop="db_type" label="类型" width="120">
          <template #default="{ row }">
            <el-tag :type="row.db_type === 'postgresql' ? 'success' : row.db_type === 'mysql' ? 'warning' : 'primary'">
              {{ row.db_type }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="host" label="主机" width="150" />
        <el-table-column prop="port" label="端口" width="80" />
        <el-table-column prop="database" label="数据库" width="150" />
        <el-table-column prop="is_active" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'">
              {{ row.is_active ? '活跃' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280">
          <template #default="{ row }">
            <el-space>
              <el-button size="small" type="primary" @click="openExplorer(row)">
                浏览
              </el-button>
              <el-button size="small" @click="showEditDialog(row)">
                编辑
              </el-button>
              <el-button size="small" type="danger" @click="deleteConnection(row)">
                删除
              </el-button>
            </el-space>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑连接' : '新建连接'"
      width="500px"
    >
      <el-form :model="formData" label-width="100px">
        <el-form-item label="名称">
          <el-input v-model="formData.name" placeholder="连接名称" />
        </el-form-item>
        <el-form-item label="数据库类型">
          <el-select v-model="formData.db_type" style="width: 100%" @change="onDbTypeChange">
            <el-option label="PostgreSQL" value="postgresql" />
            <el-option label="MySQL" value="mysql" />
            <el-option label="Redis" value="redis" />
          </el-select>
        </el-form-item>
        <el-form-item label="主机">
          <el-input v-model="formData.host" placeholder="数据库主机地址" />
        </el-form-item>
        <el-form-item label="端口">
          <el-input-number v-model="formData.port" :min="1" :max="65535" />
        </el-form-item>
        <el-form-item label="用户名" v-if="formData.db_type !== 'redis'">
          <el-input v-model="formData.username" placeholder="数据库用户名" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="formData.password"
            type="password"
            placeholder="数据库密码（Redis可选）"
            show-password
          />
        </el-form-item>
        <el-form-item :label="formData.db_type === 'redis' ? '数据库编号' : '数据库'">
          <el-input v-model="formData.database" :placeholder="formData.db_type === 'redis' ? 'Redis数据库编号(0-15)' : '数据库名称'" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-space>
          <el-button @click="testConnection" :loading="testing">
            测试连接
          </el-button>
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" @click="saveConnection" :loading="saving">
            保存
          </el-button>
        </el-space>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { connectionApi, Connection, ConnectionCreate, ConnectionUpdate } from '@/api/connection'
import { useConnectionStore } from '@/stores/connection'

const router = useRouter()
const store = useConnectionStore()

const connections = ref<Connection[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const editingId = ref<number | null>(null)
const saving = ref(false)
const testing = ref(false)

const formData = ref<ConnectionCreate>({
  name: '',
  db_type: 'postgresql',
  host: 'localhost',
  port: 5432,
  username: '',
  password: '',
  database: '',
})

const onDbTypeChange = () => {
  // 根据数据库类型设置默认端口和数据库
  if (formData.value.db_type === 'postgresql') {
    formData.value.port = 5432
    formData.value.database = ''
    formData.value.username = ''
  } else if (formData.value.db_type === 'mysql') {
    formData.value.port = 3306
    formData.value.database = ''
    formData.value.username = 'root'
  } else if (formData.value.db_type === 'redis') {
    formData.value.port = 6379
    formData.value.database = '0'
    formData.value.username = ''
  }
}

const fetchConnections = async () => {
  loading.value = true
  try {
    const response = await connectionApi.list()
    if (response.data.code === 0) {
      connections.value = response.data.data
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    ElMessage.error('获取连接列表失败')
  } finally {
    loading.value = false
  }
}

const showCreateDialog = () => {
  isEdit.value = false
  editingId.value = null
  formData.value = {
    name: '',
    db_type: 'postgresql',
    host: 'localhost',
    port: 5432,
    username: '',
    password: '',
    database: '',
  }
  dialogVisible.value = true
}

const showEditDialog = (connection: Connection) => {
  isEdit.value = true
  editingId.value = connection.id
  formData.value = {
    name: connection.name,
    db_type: connection.db_type,
    host: connection.host,
    port: connection.port,
    username: connection.username,
    password: '',
    database: connection.database,
  }
  dialogVisible.value = true
}

const testConnection = async () => {
  testing.value = true
  try {
    const response = await connectionApi.test(formData.value)
    if (response.data.code === 0) {
      ElMessage.success(response.data.msg)
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    ElMessage.error('测试连接失败')
  } finally {
    testing.value = false
  }
}

const saveConnection = async () => {
  saving.value = true
  try {
    if (isEdit.value && editingId.value) {
      const updateData: ConnectionUpdate = {
        name: formData.value.name,
        host: formData.value.host,
        port: formData.value.port,
        username: formData.value.username,
        database: formData.value.database,
      }
      if (formData.value.password) {
        updateData.password = formData.value.password
      }
      const response = await connectionApi.update(editingId.value, updateData)
      if (response.data.code === 0) {
        ElMessage.success(response.data.msg)
      } else {
        ElMessage.error(response.data.msg)
        return
      }
    } else {
      const response = await connectionApi.create(formData.value)
      if (response.data.code === 0) {
        ElMessage.success(response.data.msg)
      } else {
        ElMessage.error(response.data.msg)
        return
      }
    }
    dialogVisible.value = false
    await fetchConnections()
  } catch (error) {
    ElMessage.error('保存连接失败')
  } finally {
    saving.value = false
  }
}

const deleteConnection = async (connection: Connection) => {
  try {
    await ElMessageBox.confirm('确定要删除此连接吗？', '删除确认', {
      type: 'warning',
    })
    const response = await connectionApi.delete(connection.id)
    if (response.data.code === 0) {
      ElMessage.success(response.data.msg)
      await fetchConnections()
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除连接失败')
    }
  }
}

const openExplorer = (connection: Connection) => {
  store.setCurrentConnection(connection)
  router.push(`/explorer/${connection.id}`)
}

onMounted(() => {
  fetchConnections()
})
</script>

<style scoped>
.connection-manage {
  padding: 20px;
  height: 100%;
  overflow-y: auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>