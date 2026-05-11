<template>
  <div class="app-container">
    <el-container>
      <el-header>
        <div class="header-content">
          <h1 class="logo">Database Helper</h1>
          <el-menu mode="horizontal" :default-active="activeMenu" router>
            <el-menu-item index="/">首页</el-menu-item>
            <el-menu-item index="/connections">连接管理</el-menu-item>
            <el-menu-item index="/explorer">数据库浏览</el-menu-item>
          </el-menu>
        </div>
      </el-header>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const activeMenu = computed(() => route.path)
</script>

<style scoped>
.app-container {
  height: 100vh;
  overflow: hidden;
}

.el-container {
  height: 100%;
}

.el-header {
  background-color: #545c64;
  color: #fff;
  padding: 0 20px;
  height: 60px !important;
}

.el-main {
  padding: 0;
  height: calc(100% - 60px);
  overflow: hidden;
}

.header-content {
  display: flex;
  align-items: center;
  height: 60px;
}

.logo {
  margin: 0 20px 0 0;
  font-size: 20px;
  color: #fff;
}

.el-menu {
  background-color: transparent;
  border-bottom: none;
}

.el-menu-item {
  color: #fff;
}

.el-menu-item:hover {
  background-color: #434a50;
}

.el-menu-item.is-active {
  background-color: #434a50;
  border-bottom: 2px solid #fff;
}
</style>