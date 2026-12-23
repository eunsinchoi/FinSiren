<script setup>
import { ref } from 'vue'
import api, { getErrorMessage } from '@/api'
import PasswordCheckForm from '@/components/mypage/PasswordCheckForm.vue'
import ProfileForm from '@/components/mypage/ProfileForm.vue'
import WithdrawSection from '@/components/mypage/WithdrawSection.vue'

// 비밀번호 재확인 토큰 (10분 유효). 저장하지 않으므로 페이지를 나가면 사라짐
const verificationToken = ref('')
const profile = ref(null)
const notice = ref('')

async function handleVerified(token) {
  // 토큰이 만료되어 다시 확인한 경우에는 입력하던 내용을 유지
  if (!profile.value) {
    try {
      profile.value = (await api.get('accounts/me/')).data
    } catch (err) {
      notice.value = getErrorMessage(err)
      return
    }
  }
  verificationToken.value = token
}

function requireVerification() {
  verificationToken.value = ''
  notice.value = '확인한 지 오래되었어요. 비밀번호를 다시 입력해 주세요.'
}
</script>

<template>
  <PasswordCheckForm v-if="!verificationToken" :notice="notice" @verified="handleVerified" />
  <!-- 재확인하는 동안에도 입력하던 내용이 남도록 v-show로 숨김 -->
  <div v-if="profile" v-show="verificationToken">
    <ProfileForm
      :profile="profile"
      :verification-token="verificationToken"
      @verification-failed="requireVerification"
    />
    <WithdrawSection
      :verification-token="verificationToken"
      @verification-failed="requireVerification"
    />
  </div>
</template>
