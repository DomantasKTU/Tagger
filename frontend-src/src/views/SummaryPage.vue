<script setup>
import { computed, onMounted, ref } from 'vue'
import Header from '@/components/Header.vue'
import Footer from '@/components/Footer.vue'
import { getSummary } from '@/api/summary'

const summary = ref(null)
const loading = ref(true)
const errorMessage = ref('')

const metricGroups = computed(() => {
	if (!summary.value?.server_info) return []

	const { server_info: serverInfo } = summary.value
	return [
		{ title: 'HTTP status codes', values: serverInfo.status_codes },
		{ title: 'Request methods', values: serverInfo.methods },
		{ title: 'Most requested paths', values: serverInfo.paths },
	]
})

onMounted(async () => {
	try {
		summary.value = await getSummary()
	} catch (error) {
		errorMessage.value = error.response?.data?.detail || 'Could not load summary data.'
	} finally {
		loading.value = false
	}
})

function formatUptime(seconds) {
	const totalSeconds = Math.floor(seconds || 0)
	const days = Math.floor(totalSeconds / 86400)
	const hours = Math.floor((totalSeconds % 86400) / 3600)
	const minutes = Math.floor((totalSeconds % 3600) / 60)
	const remainingSeconds = totalSeconds % 60
	return [days && `${days}d`, hours && `${hours}h`, minutes && `${minutes}m`, `${remainingSeconds}s`]
		.filter(Boolean)
		.join(' ')
}

function formatDate(value) {
	if (!value) return 'Date unavailable'
	return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' }).format(new Date(value))
}
</script>

<template>
	<div class="summary-page">
		<Header />
		<main class="summary-content">
			<header class="page-heading">
				<h1>Overview</h1>
				<p>Platform activity and server health.</p>
			</header>

			<p v-if="loading" class="summary-message" role="status">Loading summary…</p>
			<p v-else-if="errorMessage" class="summary-message error-message" role="alert">{{ errorMessage }}</p>
			<template v-else-if="summary">
				<section class="count-grid" aria-label="Platform totals">
					<article class="count-item">
						<span class="count-label">Collections</span>
						<strong>{{ summary.counts.collections }}</strong>
					</article>
					<article class="count-item">
						<span class="count-label">Posts</span>
						<strong>{{ summary.counts.posts }}</strong>
					</article>
					<article class="count-item">
						<span class="count-label">Tags</span>
						<strong>{{ summary.counts.tags }}</strong>
					</article>
				</section>

				<section class="summary-section" aria-labelledby="top-collections-heading">
					<div class="section-heading">
						<h2 id="top-collections-heading">Top collections</h2>
						<span>By post count</span>
					</div>
					<p v-if="summary.top_collections.length === 0" class="empty-state">No collections yet.</p>
					<ol v-else class="collection-list">
						<li v-for="collection in summary.top_collections" :key="collection.id" class="collection-row">
							<div class="collection-details">
								<RouterLink :to="{ name: 'collection', params: { id: collection.id } }">
									{{ collection.name }}
								</RouterLink>
								<p>{{ collection.description || 'No description' }}</p>
								<span>{{ collection.is_public ? 'Public' : 'Private' }} · Created {{ formatDate(collection.created_at) }}</span>
							</div>
							<strong class="post-count">{{ collection.post_count }} <span>posts</span></strong>
						</li>
					</ol>
				</section>

				<section class="summary-section" aria-labelledby="server-heading">
					<div class="section-heading">
						<h2 id="server-heading">Server health</h2>
						<span>Since last restart</span>
					</div>
					<dl class="server-stats">
						<div><dt>Uptime</dt><dd>{{ formatUptime(summary.server_info.uptime_seconds) }}</dd></div>
						<div><dt>Total requests</dt><dd>{{ summary.server_info.requests.total }}</dd></div>
						<div><dt>Successful</dt><dd>{{ summary.server_info.requests.successful }}</dd></div>
						<div><dt>Failed</dt><dd>{{ summary.server_info.requests.failed }}</dd></div>
						<div><dt>Unhandled exceptions</dt><dd>{{ summary.server_info.requests.unhandled_exceptions }}</dd></div>
						<div><dt>Average latency</dt><dd>{{ summary.server_info.latency.average_ms }} ms</dd></div>
						<div><dt>Maximum latency</dt><dd>{{ summary.server_info.latency.max_ms }} ms</dd></div>
					</dl>
					<div class="metric-grid">
						<section v-for="group in metricGroups" :key="group.title" class="metric-group">
							<h3>{{ group.title }}</h3>
							<p v-if="Object.keys(group.values).length === 0" class="empty-state">No requests recorded.</p>
							<dl v-else class="metric-list">
								<div v-for="(count, label) in group.values" :key="label">
									<dt>{{ label }}</dt><dd>{{ count }}</dd>
								</div>
							</dl>
						</section>
					</div>
				</section>
			</template>
		</main>
		<Footer />
	</div>
</template>

<style scoped>
.summary-page {
	display: flex;
	min-height: 100vh;
	flex-direction: column;
	background: #f5f6f1;
	color: #20352d;
}

.summary-content {
	width: 100%;
	max-width: 1200px;
	flex: 1;
	align-self: center;
	padding: 36px clamp(16px, 4vw, 48px) 48px;
}

.page-heading h1 {
	margin: 0;
	font-size: 28px;
	line-height: 1.2;
}

.page-heading p {
	margin: 8px 0 28px;
	color: #69786f;
}

.summary-message,
.empty-state {
	color: #69786f;
}

.error-message {
	color: #a3312c;
}

.count-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	border-block: 1px solid #d9ddd5;
}

.count-item {
	display: grid;
	gap: 8px;
	padding: 18px 22px 18px 0;
}

.count-item + .count-item {
	padding-left: 22px;
	border-left: 1px solid #d9ddd5;
}

.count-label,
.section-heading > span {
	color: #69786f;
	font-size: 13px;
}

.count-item strong {
	font-size: 30px;
	line-height: 1;
	font-variant-numeric: tabular-nums;
}

.summary-section {
	margin-top: 32px;
}

.section-heading {
	display: flex;
	align-items: baseline;
	justify-content: space-between;
	gap: 16px;
	padding-bottom: 12px;
	border-bottom: 1px solid #d9ddd5;
}

.section-heading h2 {
	margin: 0;
	font-size: 18px;
}

.collection-list {
	margin: 0;
	padding: 0;
	list-style: none;
}

.collection-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 20px;
	padding: 16px 0;
	border-bottom: 1px solid #d9ddd5;
}

.collection-details {
	min-width: 0;
}

.collection-details a {
	color: #173c32;
	font-weight: 700;
	text-decoration: none;
}

.collection-details a:hover {
	text-decoration: underline;
}

.collection-details p {
	margin: 5px 0;
	overflow-wrap: anywhere;
}

.collection-details > span {
	color: #69786f;
	font-size: 12px;
}

.post-count {
	flex: 0 0 auto;
	color: #173c32;
	font-variant-numeric: tabular-nums;
}

.post-count span {
	color: #69786f;
	font-size: 12px;
	font-weight: 400;
}

.server-stats {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
	gap: 0 20px;
	margin: 0;
	padding: 10px 0;
}

.server-stats > div,
.metric-list > div {
	display: flex;
	justify-content: space-between;
	gap: 12px;
	padding: 9px 0;
	border-bottom: 1px solid #e1e4dc;
}

.server-stats dt,
.metric-list dt {
	color: #69786f;
	overflow-wrap: anywhere;
}

.server-stats dd,
.metric-list dd {
	margin: 0;
	font-variant-numeric: tabular-nums;
	text-align: right;
}

.metric-grid {
	display: grid;
	grid-template-columns: repeat(3, minmax(0, 1fr));
	gap: 24px;
	margin-top: 16px;
}

.metric-group h3 {
	margin: 0 0 8px;
	font-size: 14px;
}

.metric-list {
	margin: 0;
}

.metric-list > div {
	align-items: baseline;
	font-size: 13px;
}

@media (max-width: 700px) {
	.metric-grid {
		grid-template-columns: 1fr;
		gap: 20px;
	}
}

@media (max-width: 480px) {
	.count-item {
		padding-right: 10px;
	}

	.count-item + .count-item {
		padding-left: 10px;
	}

	.count-item strong {
		font-size: 25px;
	}

	.collection-row {
		align-items: flex-start;
	}
}
</style>