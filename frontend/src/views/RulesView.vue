<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { rulesApi, ruleGroupsApi } from '../api/rules'
import { ElMessageBox } from 'element-plus'

const rules = ref<any[]>([])
const groups = ref<any[]>([])
const activeTab = ref('rules')

const ruleTypes: Record<string, string> = {
  keyword_black: '关键词黑名单', keyword_white: '关键词白名单',
  nsfw: 'NSFW检测', ocr: 'OCR提取', nlp_semantic: 'NLP语义',
}

// ── 规则 CRUD ──
const ruleDrawer = ref(false)
const editingRule = ref<any>(null)
const ruleForm = reactive({ name: '', rule_type: 'keyword_black', config: {} as any })
const keywordInput = ref('')

const openRuleDrawer = (rule?: any) => {
  if (rule) {
    editingRule.value = rule
    ruleForm.name = rule.name
    ruleForm.rule_type = rule.rule_type
    ruleForm.config = { ...rule.config }
    keywordInput.value = (rule.config.keywords || []).join('\n')
  } else {
    editingRule.value = null
    ruleForm.name = ''
    ruleForm.rule_type = 'keyword_black'
    ruleForm.config = {}
    keywordInput.value = ''
  }
  ruleDrawer.value = true
}

const saveRule = async () => {
  if (['keyword_black', 'keyword_white'].includes(ruleForm.rule_type)) {
    ruleForm.config.keywords = keywordInput.value.split('\n').filter(Boolean)
  }
  if (['nsfw', 'nlp_semantic'].includes(ruleForm.rule_type)) {
    ruleForm.config.threshold = ruleForm.config.threshold || 0.7
  }
  if (editingRule.value) {
    await rulesApi.update(editingRule.value.id, ruleForm)
  } else {
    await rulesApi.create(ruleForm)
  }
  ruleDrawer.value = false
  fetchRules()
}

const deleteRule = async (id: string) => {
  await ElMessageBox.confirm('确定删除该规则？', '确认', { type: 'warning' })
  await rulesApi.delete(id)
  fetchRules()
}

const toggleRule = async (id: string) => {
  await rulesApi.toggle(id)
  fetchRules()
}

const fetchRules = async () => {
  try { rules.value = (await rulesApi.list()).data } catch {}
}

// ── 规则组 CRUD ──
const groupDrawer = ref(false)
const editingGroup = ref<any>(null)
const groupForm = reactive({ name: '', logic_expr: '', action: 'flag', priority: 0 })

const openGroupDrawer = (group?: any) => {
  if (group) {
    editingGroup.value = group
    groupForm.name = group.name
    groupForm.logic_expr = group.logic_expr
    groupForm.action = group.action
    groupForm.priority = group.priority
  } else {
    editingGroup.value = null
    groupForm.name = ''
    groupForm.logic_expr = ''
    groupForm.action = 'flag'
    groupForm.priority = 0
  }
  groupDrawer.value = true
}

const saveGroup = async () => {
  if (editingGroup.value) {
    await ruleGroupsApi.update(editingGroup.value.id, groupForm)
  } else {
    await ruleGroupsApi.create(groupForm)
  }
  groupDrawer.value = false
  fetchGroups()
}

const deleteGroup = async (id: string) => {
  await ElMessageBox.confirm('确定删除该规则组？', '确认', { type: 'warning' })
  await ruleGroupsApi.delete(id)
  fetchGroups()
}

const fetchGroups = async () => {
  try { groups.value = (await ruleGroupsApi.list()).data } catch {}
}

onMounted(() => { fetchRules(); fetchGroups() })
</script>

<template>
  <el-card>
    <el-tabs v-model="activeTab">
      <el-tab-pane label="规则" name="rules">
        <el-button type="primary" @click="openRuleDrawer()" style="margin-bottom: 16px">新建规则</el-button>
        <el-table :data="rules" stripe>
          <el-table-column prop="name" label="名称" />
          <el-table-column label="类型" width="140">
            <template #default="{ row }">{{ ruleTypes[row.rule_type] }}</template>
          </el-table-column>
          <el-table-column label="配置" min-width="200">
            <template #default="{ row }">
              <template v-if="['keyword_black', 'keyword_white'].includes(row.rule_type)">
                {{ (row.config.keywords || []).join(', ') }}
              </template>
              <template v-else>{{ JSON.stringify(row.config) }}</template>
            </template>
          </el-table-column>
          <el-table-column label="启用" width="80">
            <template #default="{ row }">
              <el-switch :model-value="row.enabled" @change="toggleRule(row.id)" />
            </template>
          </el-table-column>
          <el-table-column label="操作" width="160">
            <template #default="{ row }">
              <el-button text @click="openRuleDrawer(row)">编辑</el-button>
              <el-button text type="danger" @click="deleteRule(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <el-tab-pane label="规则组" name="groups">
        <el-button type="primary" @click="openGroupDrawer()" style="margin-bottom: 16px">新建规则组</el-button>
        <el-table :data="groups" stripe>
          <el-table-column prop="name" label="名称" />
          <el-table-column prop="logic_expr" label="逻辑表达式" />
          <el-table-column label="动作" width="80">
            <template #default="{ row }">
              <el-tag :type="row.action === 'reject' ? 'danger' : 'warning'">
                {{ row.action === 'reject' ? '拒绝' : '标记' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="priority" label="优先级" width="80" />
          <el-table-column label="操作" width="160">
            <template #default="{ row }">
              <el-button text @click="openGroupDrawer(row)">编辑</el-button>
              <el-button text type="danger" @click="deleteGroup(row.id)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- 规则编辑抽屉 -->
    <el-drawer v-model="ruleDrawer" :title="editingRule ? '编辑规则' : '新建规则'" size="480px">
      <el-form :model="ruleForm" label-width="80px">
        <el-form-item label="名称"><el-input v-model="ruleForm.name" /></el-form-item>
        <el-form-item label="类型">
          <el-select v-model="ruleForm.rule_type" :disabled="!!editingRule">
            <el-option v-for="(label, value) in ruleTypes" :key="value" :label="label" :value="value" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="['keyword_black', 'keyword_white'].includes(ruleForm.rule_type)" label="关键词">
          <el-input v-model="keywordInput" type="textarea" :rows="8" placeholder="每行一个关键词" />
        </el-form-item>
        <el-form-item v-if="['nsfw', 'nlp_semantic'].includes(ruleForm.rule_type)" label="阈值">
          <el-input-number v-model="ruleForm.config.threshold" :min="0" :max="1" :step="0.05" :precision="2" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="saveRule">保存</el-button>
          <el-button @click="ruleDrawer = false">取消</el-button>
        </el-form-item>
      </el-form>
    </el-drawer>

    <!-- 规则组编辑抽屉 -->
    <el-drawer v-model="groupDrawer" :title="editingGroup ? '编辑规则组' : '新建规则组'" size="480px">
      <el-form :model="groupForm" label-width="80px">
        <el-form-item label="名称"><el-input v-model="groupForm.name" /></el-form-item>
        <el-form-item label="逻辑表达式">
          <el-input v-model="groupForm.logic_expr" placeholder="例如: r1 AND (r2 OR r3)" />
        </el-form-item>
        <el-form-item label="命中动作">
          <el-radio-group v-model="groupForm.action">
            <el-radio value="flag">标记可疑</el-radio>
            <el-radio value="reject">直接拒绝</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="groupForm.priority" :min="0" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="saveGroup">保存</el-button>
          <el-button @click="groupDrawer = false">取消</el-button>
        </el-form-item>
      </el-form>
    </el-drawer>
  </el-card>
</template>
