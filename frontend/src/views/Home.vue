<template>
  <div class="home-page">
    <el-card class="welcome-card">
      <h2>欢迎使用 Database Helper</h2>
      <p>一个强大的多数据库可视化工具，支持 PostgreSQL、MySQL 等多种数据库</p>
      <el-space>
        <el-button type="primary" @click="$router.push('/connections')">
          管理连接
        </el-button>
        <el-button type="success" @click="$router.push('/explorer')">
          浏览数据库
        </el-button>
      </el-space>
    </el-card>

    <el-card class="feature-card">
      <h3>主要功能</h3>
      <el-row :gutter="20">
        <el-col :span="8">
          <el-card shadow="hover">
            <el-icon size="40"><Connection /></el-icon>
            <h4>连接管理</h4>
            <p>支持多种数据库类型，轻松管理数据库连接配置</p>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card shadow="hover">
            <el-icon size="40"><Grid /></el-icon>
            <h4>数据浏览</h4>
            <p>直观查看数据库结构，浏览表和数据</p>
          </el-card>
        </el-col>
        <el-col :span="8">
          <el-card shadow="hover">
            <el-icon size="40"><EditPen /></el-icon>
            <h4>SQL 查询</h4>
            <p>内置 SQL 编辑器，支持语法高亮和查询历史</p>
          </el-card>
        </el-col>
      </el-row>
    </el-card>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped>
.home-page {
  padding: 20px;
  height: 100%;
  overflow-y: auto;
}

.welcome-card {
  text-align: center;
  margin-bottom: 20px;
}

.welcome-card h2 {
  margin-bottom: 10px;
}

.welcome-card p {
  margin-bottom: 20px;
  color: #666;
}

.feature-card {
  margin-top: 20px;
}

.feature-card h3 {
  margin-bottom: 20px;
}

.feature-card .el-card {
  text-align: center;
  padding: 20px;
}

.feature-card .el-card h4 {
  margin: 10px 0;
}

.feature-card .el-card p {
  color: #666;
  font-size: 14px;
}
</style>