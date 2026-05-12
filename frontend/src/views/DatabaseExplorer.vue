<template>
  <div class="database-explorer">
    <el-container>
      <el-aside width="300px" class="sidebar">
        <el-card>
          <template #header>
            <div class="sidebar-header">
              <span>数据库结构</span>
              <el-select
                v-model="selectedConnection"
                placeholder="选择连接"
                size="small"
                @change="onConnectionChange"
              >
                <el-option
                  v-for="conn in connections"
                  :key="conn.id"
                  :label="conn.name"
                  :value="conn.id"
                />
              </el-select>
            </div>
          </template>

          <el-select
            v-model="selectedSchema"
            :placeholder="currentDbType === 'redis' ? '选择数据库' : '选择 Schema'"
            size="small"
            style="width: 100%; margin-bottom: 10px"
            @change="onSchemaChange"
          >
            <el-option v-for="schema in schemas" :key="schema" :label="currentDbType === 'redis' ? `DB ${schema}` : schema" :value="schema" />
          </el-select>

          <el-tree
            :data="treeData"
            :props="treeProps"
            @node-click="onNodeClick"
            highlight-current
            v-loading="treeLoading"
          >
            <template #default="{ node, data }">
              <span class="tree-node">
                <el-icon v-if="data.type === 'table'"><Grid /></el-icon>
                <el-icon v-else-if="data.type === 'column'"><Document /></el-icon>
                <span>{{ node.label }}</span>
              </span>
            </template>
          </el-tree>
        </el-card>
      </el-aside>

      <el-main class="main-content">
        <el-tabs v-model="activeTab" type="border-card">
          <el-tab-pane label="数据" name="data">
            <div v-if="currentTable">
              <el-space class="data-toolbar">
                <span>{{ currentDbType === 'redis' ? 'Key: ' : '表: ' }}{{ currentTable }}</span>
                <el-button-group>
                  <el-button @click="refreshData" :loading="dataLoading">
                    <el-icon><Refresh /></el-icon>
                  </el-button>
                </el-button-group>
                <el-tag v-if="!canEditDelete && currentDbType !== 'redis'" type="warning" size="small">
                  该表没有主键，无法编辑
                </el-tag>
              </el-space>

              <el-table
                :data="tableRows"
                :key="currentTable"
                v-loading="dataLoading"
                stripe
                border
                max-height="500"
              >
                <el-table-column
                  v-for="col in tableData.columns"
                  :key="col"
                  :prop="col"
                  :label="col"
                  min-width="120"
                >
                  <template #default="{ row }">
                    <el-tooltip
                      :content="String(row[col] ?? '')"
                      placement="top"
                      :disabled="!isLongText(row[col])"
                      popper-class="cell-tooltip"
                    >
                      <span class="cell-text">{{ row[col] ?? '' }}</span>
                    </el-tooltip>
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="120" fixed="right" v-if="canEditDelete">
                  <template #default="{ row }">
                    <el-button-group>
                      <el-button size="small" type="primary" @click="openEditDialog(row)">
                        <el-icon><Edit /></el-icon>
                      </el-button>
                      <el-button size="small" type="danger" @click="confirmDelete(row)">
                        <el-icon><Delete /></el-icon>
                      </el-button>
                    </el-button-group>
                  </template>
                </el-table-column>
              </el-table>

              <el-pagination
                v-model:current-page="currentPage"
                v-model:page-size="pageSize"
                :total="tableData.row_count"
                :page-sizes="[50, 100, 200, 500]"
                layout="total, sizes, prev, pager, next"
                @current-change="refreshData"
                @size-change="refreshData"
              />
            </div>
            <el-empty v-else description="请选择一个表" />
          </el-tab-pane>

          <!-- 编辑对话框 -->
          <el-dialog v-model="editDialogVisible" title="编辑数据" width="800px" class="edit-dialog">
            <el-form :model="editForm" label-width="140px">
              <el-form-item
                v-for="col in tableInfo?.columns || []"
                :key="col.name"
              >
                <template #label>
                  <span class="column-label">
                    {{ col.name }}
                    <el-tag
                      v-if="col.primary_key"
                      type="warning"
                      size="small"
                    >
                      主键
                    </el-tag>
                  </span>
                </template>
                <el-input
                  v-model="editForm[col.name]"
                  :disabled="col.primary_key"
                  type="textarea"
                  :rows="3"
                  :autosize="{ minRows: 2, maxRows: 10 }"
                  :placeholder="col.type"
                  class="edit-input"
                />
              </el-form-item>
            </el-form>
            <template #footer>
              <el-button @click="editDialogVisible = false">取消</el-button>
              <el-button type="primary" @click="submitEdit" :loading="editLoading">
                保存
              </el-button>
            </template>
          </el-dialog>

          <el-tab-pane label="结构" name="structure">
            <div v-if="tableInfo">
              <h4>{{ tableInfo.name }} ({{ tableInfo.schema }})</h4>
              <p>行数: {{ tableInfo.row_count }}</p>

              <el-table :data="tableInfo.columns" stripe border>
                <el-table-column prop="name" label="列名" width="150" />
                <el-table-column prop="type" label="类型" width="150" />
                <el-table-column prop="nullable" label="可空" width="80">
                  <template #default="{ row }">
                    <el-tag :type="row.nullable ? 'success' : 'danger'" size="small">
                      {{ row.nullable ? 'YES' : 'NO' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="primary_key" label="主键" width="80">
                  <template #default="{ row }">
                    <el-tag v-if="row.primary_key" type="warning" size="small">PK</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="default" label="默认值" />
              </el-table>

              <h5 style="margin-top: 20px">索引</h5>
              <el-table :data="tableInfo.indexes" stripe border>
                <el-table-column prop="name" label="索引名" width="200" />
                <el-table-column prop="columns" label="列" />
                <el-table-column prop="unique" label="唯一" width="80">
                  <template #default="{ row }">
                    <el-tag :type="row.unique ? 'success' : 'info'" size="small">
                      {{ row.unique ? 'YES' : 'NO' }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>
            </div>
            <el-empty v-else description="请选择一个表" />
          </el-tab-pane>

          <el-tab-pane label="查询" name="query">
            <div class="query-panel">
              <div class="editor-container" ref="editorContainer"></div>
              <el-space class="query-toolbar">
                <el-button type="primary" @click="executeQuery" :loading="queryLoading">
                  执行查询
                </el-button>
                <el-button @click="clearEditor">清空</el-button>
              </el-space>

              <div v-if="queryResult" class="query-result">
                <el-alert
                  v-if="queryResult.has_error"
                  type="error"
                  :title="queryResult.error_message"
                  show-icon
                  style="margin-bottom: 10px"
                />
                <el-alert
                  v-else-if="queryResult.truncated"
                  type="warning"
                  :title="`查询返回 ${queryResult.row_count} 行，已截断显示前 ${queryResult.returned_rows} 行。耗时 ${queryResult.execution_time_ms}ms`"
                  show-icon
                  style="margin-bottom: 10px"
                />
                <el-alert
                  v-else
                  type="success"
                  :title="`执行成功，返回 ${queryResult.row_count} 行，耗时 ${queryResult.execution_time_ms}ms`"
                  show-icon
                  style="margin-bottom: 10px"
                />
                <el-table
                  v-if="!queryResult.has_error && queryRows.length"
                  :data="queryRows"
                  stripe
                  border
                  max-height="300"
                >
                  <el-table-column
                    v-for="col in queryResult.columns"
                    :key="col"
                    :prop="col"
                    :label="col"
                    min-width="120"
                  >
                    <template #default="{ row }">
                      <el-tooltip
                        :content="String(row[col] ?? '')"
                        placement="top"
                        :disabled="!isLongText(row[col])"
                        popper-class="cell-tooltip"
                      >
                        <span class="cell-text">{{ row[col] ?? '' }}</span>
                      </el-tooltip>
                    </template>
                  </el-table-column>
                </el-table>
              </div>

              <h5 style="margin-top: 20px">查询历史</h5>
              <el-table :data="queryHistory" stripe max-height="200">
                <el-table-column prop="sql" label="SQL" show-overflow-tooltip />
                <el-table-column prop="executed_at" label="时间" width="180">
                  <template #default="{ row }">
                    {{ new Date(row.executed_at).toLocaleString() }}
                  </template>
                </el-table-column>
                <el-table-column prop="execution_time_ms" label="耗时" width="80" />
                <el-table-column label="操作" width="80">
                  <template #default="{ row }">
                    <el-button size="small" @click="loadHistory(row)">
                      加载
                    </el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-main>
    </el-container>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick, computed } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as monaco from 'monaco-editor'
import { connectionApi, Connection } from '@/api/connection'
import { databaseApi, queryApi, rowApi, TableInfo, QueryResult, QueryHistory } from '@/api/database'
import { useConnectionStore } from '@/stores/connection'

const route = useRoute()
const store = useConnectionStore()

const connections = ref<Connection[]>([])
const selectedConnection = ref<number | null>(null)
const currentDbType = ref<string>('postgresql')  // 当前数据库类型
const schemas = ref<string[]>([])
const selectedSchema = ref<string>('')
const treeData = ref<any[]>([])
const treeLoading = ref(false)
const treeProps = {
  children: 'children',
  label: 'label',
}

const activeTab = ref('data')
const currentTable = ref<string>('')
const tableInfo = ref<TableInfo | null>(null)
const tableData = ref<QueryResult>({ columns: [], rows: [], row_count: 0, returned_rows: 0, truncated: false, execution_time_ms: 0, has_error: false, error_message: null })
const tableRows = ref<any[]>([])
const dataLoading = ref(false)
const currentPage = ref(1)
const pageSize = ref(100)

const queryLoading = ref(false)
const queryResult = ref<QueryResult | null>(null)
const queryRows = ref<any[]>([])
const queryHistory = ref<QueryHistory[]>([])
const editorContainer = ref<HTMLElement | null>(null)
let editor: monaco.editor.IStandaloneCodeEditor | null = null

const fetchConnections = async () => {
  try {
    const response = await connectionApi.list()
    if (response.data.code === 0) {
      connections.value = response.data.data

      if (route.params.connectionId) {
        selectedConnection.value = Number(route.params.connectionId)
      } else if (connections.value.length > 0) {
        selectedConnection.value = connections.value[0].id
      }

      if (selectedConnection.value) {
        // 设置当前数据库类型
        const conn = connections.value.find(c => c.id === selectedConnection.value)
        if (conn) {
          currentDbType.value = conn.db_type
        }
        await loadSchemas()
      }
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    ElMessage.error('获取连接列表失败')
  }
}

const loadSchemas = async () => {
  if (!selectedConnection.value) return
  treeLoading.value = true
  try {
    const response = await databaseApi.getSchemas(selectedConnection.value)
    if (response.data.code === 0) {
      schemas.value = response.data.data.schemas
      if (schemas.value.length > 0) {
        selectedSchema.value = schemas.value[0]
        await loadTables()
      }
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    ElMessage.error('获取 Schema 失败')
  } finally {
    treeLoading.value = false
  }
}

const loadTables = async () => {
  if (!selectedConnection.value) return
  treeLoading.value = true
  try {
    const response = await databaseApi.getTables(selectedConnection.value, selectedSchema.value)
    if (response.data.code === 0) {
      const tables = response.data.data.tables

      treeData.value = tables.map((tableName: string) => ({
        label: tableName,
        type: 'table',
        name: tableName,
        children: [],
      }))
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    ElMessage.error('获取表列表失败')
  } finally {
    treeLoading.value = false
  }
}

const onConnectionChange = async () => {
  currentTable.value = ''
  tableInfo.value = null
  tableData.value = { columns: [], rows: [], row_count: 0, returned_rows: 0, truncated: false, execution_time_ms: 0, has_error: false, error_message: null }
  tableRows.value = []
  // 更新当前数据库类型
  const conn = connections.value.find(c => c.id === selectedConnection.value)
  if (conn) {
    currentDbType.value = conn.db_type
  }
  await loadSchemas()
}

const onSchemaChange = async () => {
  currentTable.value = ''
  tableInfo.value = null
  tableData.value = { columns: [], rows: [], row_count: 0, returned_rows: 0, truncated: false, execution_time_ms: 0, has_error: false, error_message: null }
  tableRows.value = []
  await loadTables()
}

const onNodeClick = async (data: any) => {
  if (data.type === 'table') {
    currentTable.value = data.name
    await loadTableInfo()
    await refreshData()
  }
}

const loadTableInfo = async () => {
  if (!selectedConnection.value || !currentTable.value) return
  dataLoading.value = true
  try {
    const response = await databaseApi.getTableDetail(
      selectedConnection.value,
      currentTable.value,
      selectedSchema.value
    )
    if (response.data.code === 0) {
      tableInfo.value = response.data.data
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    ElMessage.error('获取表结构失败')
  } finally {
    dataLoading.value = false
  }
}

const refreshData = async () => {
  if (!selectedConnection.value || !currentTable.value) return
  dataLoading.value = true
  try {
    const response = await databaseApi.getTableData(
      selectedConnection.value,
      currentTable.value,
      selectedSchema.value,
      currentPage.value,
      pageSize.value
    )
    if (response.data.code === 0) {
      tableData.value = response.data.data
      tableRows.value = response.data.data.rows.map((row: any[]) => {
        const obj: Record<string, any> = {}
        response.data.data.columns.forEach((col: string, index: number) => {
          obj[col] = row[index]
        })
        return obj
      })
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    ElMessage.error('获取数据失败')
  } finally {
    dataLoading.value = false
  }
}

const initEditor = async () => {
  await nextTick()
  if (editorContainer.value) {
    editor = monaco.editor.create(editorContainer.value, {
      value: '',
      language: 'sql',
      theme: 'vs',
      minimap: { enabled: false },
      height: 200,
      automaticLayout: true,
    })
    editorContainer.value.style.height = '200px'
  }
}

const executeQuery = async () => {
  if (!selectedConnection.value || !editor) return
  const sql = editor.getValue()
  if (!sql.trim()) {
    ElMessage.warning('请输入 SQL 语句')
    return
  }

  queryLoading.value = true
  try {
    const response = await queryApi.execute(selectedConnection.value, sql, selectedSchema.value)
    if (response.data.code === 0) {
      queryResult.value = response.data.data
      queryRows.value = response.data.data.rows.map((row: any[]) => {
        const obj: Record<string, any> = {}
        response.data.data.columns.forEach((col: string, index: number) => {
          obj[col] = row[index]
        })
        return obj
      })
      await loadQueryHistory()
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    ElMessage.error('执行查询失败')
  } finally {
    queryLoading.value = false
  }
}

const clearEditor = () => {
  if (editor) {
    editor.setValue('')
  }
  queryResult.value = null
  queryRows.value = []
}

const loadQueryHistory = async () => {
  if (!selectedConnection.value) return
  try {
    const response = await queryApi.getHistory(selectedConnection.value)
    if (response.data.code === 0) {
      queryHistory.value = response.data.data.items
    }
  } catch (error) {
    console.error('获取查询历史失败')
  }
}

const loadHistory = (history: QueryHistory) => {
  if (editor) {
    editor.setValue(history.sql)
  }
}

const isLongText = (value: any): boolean => {
  const str = String(value ?? '')
  return str.length > 50 || str.includes('\n')
}

// 主键列识别
const primaryKeyColumns = computed(() => {
  if (!tableInfo.value) return []
  return tableInfo.value.columns.filter(col => col.primary_key)
})

// 是否可编辑/删除
const canEditDelete = computed(() => {
  if (currentDbType.value === 'redis') return true
  return primaryKeyColumns.value.length > 0
})

// 编辑对话框
const editDialogVisible = ref(false)
const editForm = ref<Record<string, any>>({})
const editLoading = ref(false)

const openEditDialog = (row: any) => {
  if (!canEditDelete.value) {
    ElMessage.warning('该表没有主键，无法唯一标识行')
    return
  }
  editForm.value = { ...row }
  editDialogVisible.value = true
}

const submitEdit = async () => {
  if (!selectedConnection.value || !currentTable.value) return

  editLoading.value = true
  try {
    // 提取主键值
    const primaryKeys: Record<string, any> = {}
    for (const col of primaryKeyColumns.value) {
      primaryKeys[col.name] = editForm.value[col.name]
    }

    // 提取新值（排除主键）
    const newValues: Record<string, any> = {}
    for (const col of tableInfo.value?.columns || []) {
      if (!col.primary_key) {
        newValues[col.name] = editForm.value[col.name]
      }
    }

    const response = await rowApi.update(selectedConnection.value, {
      table_name: currentTable.value,
      schema: selectedSchema.value,
      primary_keys: primaryKeys,
      new_values: newValues,
    })

    if (response.data.code === 0) {
      ElMessage.success(response.data.msg)
      editDialogVisible.value = false
      await refreshData()
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    ElMessage.error('更新失败')
  } finally {
    editLoading.value = false
  }
}

// 删除确认
const confirmDelete = async (row: any) => {
  if (!canEditDelete.value) {
    ElMessage.warning('该表没有主键，无法唯一标识行')
    return
  }

  const pkValues = primaryKeyColumns.value.map(col => `${col.name}: ${row[col.name]}`).join(', ')

  try {
    await ElMessageBox.confirm(
      `确定要删除这条数据吗？\n主键: ${pkValues}`,
      '删除确认',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    await executeDelete(row)
  } catch {
    // 用户取消
  }
}

const executeDelete = async (row: any) => {
  if (!selectedConnection.value || !currentTable.value) return

  try {
    const primaryKeys: Record<string, any> = {}
    for (const col of primaryKeyColumns.value) {
      primaryKeys[col.name] = row[col.name]
    }

    const response = await rowApi.delete(selectedConnection.value, {
      table_name: currentTable.value,
      schema: selectedSchema.value,
      primary_keys: primaryKeys,
    })

    if (response.data.code === 0) {
      ElMessage.success(response.data.msg)
      await refreshData()
    } else {
      ElMessage.error(response.data.msg)
    }
  } catch (error) {
    ElMessage.error('删除失败')
  }
}

watch(activeTab, async (newTab) => {
  if (newTab === 'query') {
    await initEditor()
    await loadQueryHistory()
  }
})

onMounted(async () => {
  await fetchConnections()
})
</script>

<style scoped>
.database-explorer {
  height: 100%;
  overflow: hidden;
}

.el-container {
  height: 100%;
}

.sidebar {
  background-color: #f5f7fa;
  padding: 10px;
  overflow-y: auto;
}

.sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.sidebar-header .el-select {
  width: 150px;
}

.tree-node {
  display: flex;
  align-items: center;
  gap: 5px;
}

.main-content {
  padding: 10px;
  overflow-y: auto;
}

.data-toolbar {
  margin-bottom: 10px;
}

.query-panel {
  display: flex;
  flex-direction: column;
}

.editor-container {
  border: 1px solid #dcdfe6;
  margin-bottom: 10px;
}

.query-toolbar {
  margin-bottom: 10px;
}

.query-result {
  margin-top: 10px;
}

.cell-text {
  display: block;
  max-height: 60px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: pre-wrap;
  word-break: break-all;
}

.column-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.edit-input {
  width: 100%;
}

.edit-input :deep(.el-textarea__inner) {
  font-family: inherit;
}
</style>

<style>
.cell-tooltip {
  max-width: 400px;
  white-space: pre-wrap;
  word-break: break-all;
}

/* 编辑对话框高度限制 */
.el-overlay .el-dialog.edit-dialog .el-dialog__body {
  max-height: 60vh;
  overflow-y: auto;
}
</style>